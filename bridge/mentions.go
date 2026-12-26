// mautrix-discord - A Matrix-Discord puppeting bridge.
// Copyright (C) 2026 Cosmos OS contributors
//
// This program is free software: you can redistribute it and/or modify
// it under the terms of the GNU Affero General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
//
// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU Affero General Public License for more details.
//
// You should have received a copy of the GNU Affero General Public License
// along with this program.  If not, see <https://www.gnu.org/licenses/>.

// This file is not part of upstream mautrix-discord. The build of
// https://github.com/CosmosOS/chat.gocosmos.org (bridge/) adds it, with the
// calls that upstream.patch puts into upstream's files.
//
// Someone who has an account on both sides under the same name is mentioned
// on both.
//
// Upstream knows that a Matrix account and a Discord user are one person
// only when that person logged in to the bridge, which nobody does on a
// bridge that relays through webhooks. Here an account of this homeserver
// and a Discord user are taken for the same person when the account's
// localpart is the Discord username: @zarlo:example.org and the user zarlo.
//
// Discord to Matrix: a mention of a Discord user also names the account of
// that name in m.mentions, when the account is in the room. The text of the
// message is upstream's, with the pill of the user's ghost: only the list of
// who is notified grows.
// Matrix to Discord: a mention of an account, which upstream writes as the
// account's display name, becomes a mention of the member of the guild who
// has that username, when Discord says there is one now.
//
// The same name is not proof of the same person, and nothing here needs it
// to be: a mention only notifies. Whoever can mention the account can
// already mention the Discord user through their ghost, and the reverse.
//
// All of this runs while a message is being passed on, in a loop that has
// no recover of its own. Whatever fails leaves the mention as upstream
// writes it, and nothing but a mention is ever touched.

package main

import (
	"context"
	"errors"
	"fmt"
	"os"
	"regexp"
	"slices"
	"strings"
	"sync"
	"time"

	"github.com/bwmarrin/discordgo"
	"github.com/rs/zerolog"
	"maunium.net/go/mautrix/format"
	"maunium.net/go/mautrix/id"
)

// namesakeMentionsEnv turns the matching on when it is "on". Anything else
// leaves mentions as upstream handles them.
const namesakeMentionsEnv = "COSMOS_NAMESAKE_MENTIONS"

// cosmosNamesakes is nil until the bridge starts with the matching on, which
// is also how upstream's own tests run.
var cosmosNamesakes *namesakes

type namesakes struct {
	domain   string                                        // the homeserver whose accounts are matched
	joined   func(roomID id.RoomID, userID id.UserID) bool // the bridge's record of who is in a room
	reserved func(userID id.UserID) bool                   // a ghost of the bridge, or its bot
	members  *guildMembers                                 // asks Discord who has a username
	pill     format.PillConverter                          // the converter installed before this one
	log      zerolog.Logger
}

// installNamesakeMentions turns the matching on. Init calls it after the
// pill converter of links.go is installed: this one goes around it.
func (br *DiscordBridge) installNamesakeMentions() {
	log := br.ZLog.With().Str("component", "cosmos mentions").Logger()
	if os.Getenv(namesakeMentionsEnv) != "on" {
		log.Info().Msg("Mentions are upstream's: " + namesakeMentionsEnv + " is not \"on\"")
		return
	}
	n := &namesakes{
		domain: br.AS.HomeserverDomain,
		joined: func(roomID id.RoomID, userID id.UserID) bool {
			return br.StateStore.IsInRoom(roomID, userID)
		},
		reserved: func(userID id.UserID) bool {
			return userID == br.Bot.UserID || br.IsGhost(userID)
		},
		members: &guildMembers{search: br.searchGuildMember, timeout: memberTimeout, budget: memberBudget, log: log},
		pill:    matrixHTMLParser.PillConverter,
		log:     log,
	}
	if n.pill == nil {
		n.pill = br.pillConverter
	}
	cosmosNamesakes = n
	matrixHTMLParser.PillConverter = n.convertPill
	log.Info().Str("domain", n.domain).Msg("A mention of someone who has the same name on both sides reaches both")
}

// recovered is deferred around a lookup. The database layer panics on a
// query error, and a lookup that fails must never cost the message.
func (n *namesakes) recovered(giveUp func()) {
	if err := recover(); err != nil {
		n.log.Error().Interface("panic", err).Msg("Matching a mention failed, the mention is left as upstream writes it")
		giveUp()
	}
}

// Discord's rule for a username since 2023: 2 to 32 of these characters,
// unique among all its users. Every one of them is allowed in the localpart
// of a Matrix account, so a username and a localpart are compared as they
// are.
var discordUsernameRegex = regexp.MustCompile(`^[a-z0-9_.]{2,32}$`)

// uniqueUsername tells whether a Discord user's username names that user
// alone: not one of the old names that came with four digits and could be
// shared (bots still have those).
func uniqueUsername(user *discordgo.User) bool {
	return (user.Discriminator == "" || user.Discriminator == "0") && discordUsernameRegex.MatchString(user.Username)
}

// --- Discord to Matrix -----------------------------------------------------

// namesakeAccounts is the Matrix account that has the name of a Discord user
// who was mentioned, when that account is in the portal's room, and nothing
// otherwise. convertDiscordMentions adds it to m.mentions beside the user's
// ghost. Discord itself gives the username, in the message that mentions.
func (portal *Portal) namesakeAccounts(user *discordgo.User) (accounts []id.UserID) {
	n := cosmosNamesakes
	if n == nil || user == nil || portal == nil || portal.Portal == nil || portal.GuildID == "" || portal.MXID == "" {
		return nil
	}
	defer n.recovered(func() { accounts = nil })
	if user.Bot || !uniqueUsername(user) {
		return nil
	}
	account := id.NewUserID(user.Username, n.domain)
	if n.reserved(account) || !n.joined(portal.MXID, account) {
		return nil
	}
	return []id.UserID{account}
}

// --- Matrix to Discord -----------------------------------------------------

// convertPill is the bridge's pill converter: the one installed before it,
// then the member of the guild who has the name of a mentioned account.
func (n *namesakes) convertPill(displayname, mxid, eventID string, ctx format.Context) (converted string) {
	converted = n.pill(displayname, mxid, eventID, ctx)
	// Upstream gives the display name back when it knows no Discord user for
	// the account, and when the message does not mention the account
	if converted != displayname || !strings.HasPrefix(mxid, "@") {
		return converted
	}
	defer n.recovered(func() { converted = displayname })
	if mention, ok := n.discordMention(id.UserID(mxid), ctx); ok {
		return mention
	}
	return converted
}

// discordMention is the Discord mention for a pill of a Matrix account, and
// the permission to notify that goes with it.
func (n *namesakes) discordMention(account id.UserID, ctx format.Context) (string, bool) {
	// Upstream's own rule for ghosts: a pill that the message's m.mentions
	// does not name is text, not a mention
	if named, _ := ctx.ReturnData[formatterContextInputAllowedMentionsKey].([]id.UserID); named != nil && !slices.Contains(named, account) {
		return "", false
	}
	// The quoted message some clients repeat above a reply is not a mention
	if ctx.TagStack.Has("mx-reply") {
		return "", false
	}
	notified, _ := ctx.ReturnData[formatterContextAllowedMentionsKey].(*discordgo.MessageAllowedMentions)
	portal, _ := ctx.ReturnData[formatterContextPortalKey].(*Portal)
	if notified == nil || portal == nil || portal.Portal == nil || portal.GuildID == "" || portal.MXID == "" {
		return "", false
	}
	localpart, server, found := strings.Cut(strings.TrimPrefix(string(account), "@"), ":")
	if !found || server != n.domain || !discordUsernameRegex.MatchString(localpart) {
		return "", false
	}
	if n.reserved(account) || !n.joined(portal.MXID, account) {
		return "", false
	}
	discordID, ok := n.members.find(portal.GuildID, localpart)
	// What is written raw into a Discord message is digits and nothing else
	if !ok || !isSnowflake(discordID) {
		return "", false
	}
	notified.Users = appendIfNotContains(notified.Users, discordID)
	return "<@" + discordID + ">", true
}

// --- Who has a username on Discord -----------------------------------------

// guildMembers asks Discord which member of a guild has a username.
//
// The messages of a channel, in both directions, wait for each lookup. What
// Discord can cost them is therefore bounded: an answer is remembered for
// memberMemory, a lookup makes a message wait memberTimeout at most, and
// once the lookups of memberRetryAfter have waited more than memberBudget
// together, or one has failed, Discord is not asked for memberRetryAfter.
// Mentions are upstream's meanwhile.
type guildMembers struct {
	search  func(guildID, username string) (discordID string, err error) // "" when nobody has the name
	timeout time.Duration
	budget  time.Duration
	log     zerolog.Logger

	lock       sync.Mutex
	answers    map[string]memberMemo
	quietUntil time.Time     // Discord is not asked before
	windowEnd  time.Time     // when the time waited is counted from zero again
	waited     time.Duration // time spent in lookups since the window started
}

const (
	memberTimeout     = 2 * time.Second
	memberBudget      = time.Second
	memberRetryAfter  = 30 * time.Second
	memberMemory      = 5 * time.Minute
	memberMemoryMax   = 512
	memberSearchLimit = 100
)

// memberMemo is an answer of Discord, kept for memberMemory.
type memberMemo struct {
	discordID string // "" when nobody has the name
	until     time.Time
}

type memberAnswer struct {
	discordID string
	err       error
}

var errMemberSlow = errors.New("the lookups took too long")

// find returns the id of the member who has the username. It finds nobody
// when Discord says so, when Discord does not answer in time, and while it
// is not asked.
func (g *guildMembers) find(guildID, username string) (string, bool) {
	key := guildID + "/" + username
	start := time.Now()
	g.lock.Lock()
	memo, remembered := g.answers[key]
	quiet := start.Before(g.quietUntil)
	g.lock.Unlock()
	if remembered && start.Before(memo.until) {
		return memo.discordID, memo.discordID != ""
	}
	if quiet {
		return "", false
	}
	// Discord's client sleeps on a rate limit before it sends anything, and
	// no context shortens that: the search runs beside the message, which
	// waits for it no longer than the timeout
	answered := make(chan memberAnswer, 1)
	go func() {
		var answer memberAnswer
		defer func() {
			if err := recover(); err != nil {
				answer = memberAnswer{err: fmt.Errorf("panic: %v", err)}
			}
			answered <- answer
		}()
		answer.discordID, answer.err = g.search(guildID, username)
	}()
	timer := time.NewTimer(g.timeout)
	defer timer.Stop()
	select {
	case answer := <-answered:
		g.settle(key, answer, time.Since(start))
		return answer.discordID, answer.err == nil && answer.discordID != ""
	case <-timer.C:
		// The answer is kept for the next mention when it comes
		go func() {
			if answer := <-answered; answer.err == nil {
				g.lock.Lock()
				g.remember(key, answer.discordID, time.Now())
				g.lock.Unlock()
			}
		}()
		g.settle(key, memberAnswer{err: errMemberSlow}, time.Since(start))
		return "", false
	}
}

// remember keeps an answer. The lock is held.
func (g *guildMembers) remember(key, discordID string, now time.Time) {
	if g.answers == nil || len(g.answers) >= memberMemoryMax {
		g.answers = make(map[string]memberMemo)
	}
	g.answers[key] = memberMemo{discordID: discordID, until: now.Add(memberMemory)}
}

// settle remembers an answer, counts the time the lookup took and starts
// the pause when Discord failed or has cost too much time.
func (g *guildMembers) settle(key string, answer memberAnswer, took time.Duration) {
	g.lock.Lock()
	defer g.lock.Unlock()
	now := time.Now()
	if now.After(g.windowEnd) {
		g.windowEnd = now.Add(memberRetryAfter)
		g.waited = 0
	}
	g.waited += took
	err := answer.err
	if err == nil {
		g.remember(key, answer.discordID, now)
		if g.waited <= g.budget {
			return
		}
		err = errMemberSlow
	}
	g.quietUntil = now.Add(memberRetryAfter)
	g.waited = 0
	g.log.Warn().Err(err).Dur("took", took).Dur("retry_after", memberRetryAfter).
		Msg("Discord is not asked who has a username for a while, mentions are upstream's meanwhile")
}

var errNoBot = errors.New("the bridge is not connected to Discord as a bot")

// searchGuildMember is the search the running bridge makes.
func (br *DiscordBridge) searchGuildMember(guildID, username string) (string, error) {
	session := br.botSession()
	if session == nil {
		return "", errNoBot
	}
	return memberWithUsername(session, guildID, username)
}

// botSession is the connection of a bot the bridge is logged in as. A
// person's own Discord account, logged in to the bridge, is never used to
// look anyone up.
func (br *DiscordBridge) botSession() *discordgo.Session {
	for _, user := range br.getAllUsersWithToken() {
		if session := user.Session; session != nil && !session.IsUser {
			return session
		}
	}
	return nil
}

// memberWithUsername asks Discord for the members of a guild whose username
// or nickname starts with the name, and returns the id of the one whose
// username is that name exactly, or "". One request: an answer that says
// "too many requests" is a failure here, not something to wait out.
func memberWithUsername(session *discordgo.Session, guildID, username string) (string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), memberTimeout)
	defer cancel()
	members, err := session.GuildMembersSearch(guildID, username, memberSearchLimit,
		discordgo.WithContext(ctx), discordgo.WithRetryOnRatelimit(false), discordgo.WithRestRetries(0))
	if err != nil {
		return "", err
	}
	for _, member := range members {
		if user := member.User; user != nil && user.Username == username && !user.Bot && uniqueUsername(user) {
			return user.ID, nil
		}
	}
	return "", nil
}
