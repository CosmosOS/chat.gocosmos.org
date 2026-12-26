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

// Tests of mentions.go, which is not part of upstream mautrix-discord. The
// build runs them before it compiles the bridge.

package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"math/rand"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/bwmarrin/discordgo"
	"github.com/rs/zerolog"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"go.mau.fi/util/dbutil"
	"go.mau.fi/util/variationselector"
	"maunium.net/go/maulogger/v2"
	"maunium.net/go/mautrix/appservice"
	"maunium.net/go/mautrix/bridge/bridgeconfig"
	"maunium.net/go/mautrix/event"
	"maunium.net/go/mautrix/format"
	"maunium.net/go/mautrix/id"
	"maunium.net/go/mautrix/sqlstatestore"

	"go.mau.fi/mautrix-discord/config"
	"go.mau.fi/mautrix-discord/database"
)

// The cast of these tests, in the guild 100 of links_test.go.
//
// On both sides under one name: zarlo (Discord id 7001), soultron17 (7002)
// and lurker (7003), whom the bridge has never seen write. On Discord alone:
// the users 8001 and 8002, and a bot that took the name of an account.
// On Matrix alone: matrix.only. The account elsewhere is zarlo's neighbour on
// Discord (7004) but sits in #news, not in #general. gone.away left Discord.
const (
	testGeneral = id.RoomID("!general:example.org")
	testNews    = id.RoomID("!news:example.org")
)

// newTestBridge is a bridge with a database, a config and a state store and
// nothing else: enough for upstream's own handling of mentions to run, so
// the tests go through upstream's functions, not through stand-ins.
func newTestBridge(t *testing.T) *DiscordBridge {
	db := newTestDB(t)
	log := zerolog.Nop()
	br := &DiscordBridge{
		Config:              &config.Config{BaseConfig: &bridgeconfig.BaseConfig{}},
		DB:                  db,
		usersByMXID:         make(map[id.UserID]*User),
		usersByID:           make(map[string]*User),
		managementRooms:     make(map[id.RoomID]*User),
		portalsByMXID:       make(map[id.RoomID]*Portal),
		portalsByID:         make(map[database.PortalKey]*Portal),
		guildsByMXID:        make(map[id.RoomID]*Guild),
		guildsByID:          make(map[string]*Guild),
		puppets:             make(map[string]*Puppet),
		puppetsByCustomMXID: make(map[id.UserID]*Puppet),
	}
	br.ZLog = &log
	br.Log = maulogger.Create()
	br.Bot = &appservice.IntentAPI{UserID: "@discordbot:example.org"}
	br.AS = &appservice.AppService{HomeserverDomain: "example.org"}
	br.Config.Homeserver.Domain = "example.org"
	br.Config.Bridge.UsernameTemplate = "discord_{{.}}"
	// Parses the templates of the fields set above
	require.NoError(t, br.Config.Bridge.UnmarshalYAML(func(interface{}) error { return nil }))
	br.StateStore = sqlstatestore.NewSQLStateStore(db.Database, dbutil.NoopLogger, true)
	require.NoError(t, br.StateStore.Upgrade())
	return br
}

// fakeDiscord answers the search for a member by username and keeps what it
// was asked.
type fakeDiscord struct {
	lock    sync.Mutex
	members map[string]string // username -> id, in guild 100
	asked   []string
	delay   time.Duration
	fail    error
	panics  bool
}

func (d *fakeDiscord) search(guildID, username string) (string, error) {
	d.lock.Lock()
	d.asked = append(d.asked, guildID+"/"+username)
	delay, fail, panics, found := d.delay, d.fail, d.panics, d.members[username]
	d.lock.Unlock()
	time.Sleep(delay)
	if panics {
		panic("the database is gone")
	}
	if fail != nil || guildID != "100" {
		return "", fail
	}
	return found, nil
}

// questions returns what Discord was asked since the last call.
func (d *fakeDiscord) questions() []string {
	d.lock.Lock()
	defer d.lock.Unlock()
	asked := d.asked
	d.asked = nil
	return asked
}

func (d *fakeDiscord) set(change func(d *fakeDiscord)) {
	d.lock.Lock()
	defer d.lock.Unlock()
	change(d)
}

// newTestNamesakes turns the matching on over a test bridge: upstream's own
// pill converter, the bridge's real state store, and a made-up Discord.
func newTestNamesakes(t *testing.T) (*namesakes, *DiscordBridge, *fakeDiscord) {
	br := newTestBridge(t)
	discord := &fakeDiscord{members: map[string]string{
		"zarlo": "7001", "soultron17": "7002", "lurker": "7003", "elsewhere": "7004",
	}}
	for room, accounts := range map[id.RoomID][]id.UserID{
		testGeneral: {
			"@zarlo:example.org", "@soultron17:example.org", "@lurker:example.org", "@matrix.only:example.org",
			"@gone.away:example.org", "@zarlo:other.org", "@discordbot:example.org", "@discord_8001:example.org",
			"@discord_8002:example.org", "@a:example.org", "@with-dash:example.org", "@taken.by.a.bot:example.org",
		},
		testNews: {"@elsewhere:example.org", "@zarlo:example.org"},
	} {
		for _, account := range accounts {
			br.StateStore.SetMembership(room, account, event.MembershipJoin)
		}
	}
	br.StateStore.SetMembership(testGeneral, "@invited:example.org", event.MembershipInvite)
	br.StateStore.SetMembership(testGeneral, "@left:example.org", event.MembershipLeave)
	br.StateStore.SetMembership(testGeneral, "@banned:example.org", event.MembershipBan)
	discord.members["invited"], discord.members["left"], discord.members["banned"] = "7011", "7012", "7013"

	n := &namesakes{
		domain: "example.org",
		joined: func(roomID id.RoomID, userID id.UserID) bool { return br.StateStore.IsInRoom(roomID, userID) },
		reserved: func(userID id.UserID) bool {
			return userID == br.Bot.UserID || br.IsGhost(userID)
		},
		members: &guildMembers{search: discord.search, budget: memberBudget, log: zerolog.Nop()},
		pill:    br.pillConverter,
		log:     zerolog.Nop(),
	}
	previous, previousPill := cosmosNamesakes, matrixHTMLParser.PillConverter
	cosmosNamesakes = n
	matrixHTMLParser.PillConverter = n.convertPill
	t.Cleanup(func() {
		cosmosNamesakes = previous
		matrixHTMLParser.PillConverter = previousPill
	})
	return n, br, discord
}

// forgetMembers makes Discord be asked again: no answer remembered, no
// pause, a new window.
func forgetMembers(n *namesakes) {
	n.members.forget(true)
}

// forget ends the pause and the window, and drops the answers when asked to.
func (g *guildMembers) forget(answers bool) {
	g.lock.Lock()
	defer g.lock.Unlock()
	if answers {
		g.answers = nil
	}
	g.quietUntil, g.windowEnd, g.waited, g.asked = time.Time{}, time.Time{}, 0, 0
}

func (g *guildMembers) paused() bool {
	g.lock.Lock()
	defer g.lock.Unlock()
	return time.Now().Before(g.quietUntil)
}

func membersPaused(n *namesakes) bool {
	return n.members.paused()
}

func testPortal(br *DiscordBridge, guild string, room id.RoomID) *Portal {
	return &Portal{Portal: &database.Portal{GuildID: guild, MXID: room}, bridge: br}
}

func discordUser(userID, username string) *discordgo.User {
	return &discordgo.User{ID: userID, Username: username, Discriminator: "0"}
}

// --- Discord to Matrix -----------------------------------------------------

func TestDiscordMentionNamesTheNamesake(t *testing.T) {
	_, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	// Through upstream's own function, the one the patch adds a line to
	mentioned := func(portal *Portal, users ...*discordgo.User) []id.UserID {
		return portal.convertDiscordMentions(&discordgo.Message{Mentions: users}, false).UserIDs
	}
	ghost := func(userID string) id.UserID { return br.FormatPuppetMXID(userID) }
	require.Equal(t, id.UserID("@discord_7001:example.org"), ghost("7001"))
	for _, name := range []string{strings.Repeat("b", 32), strings.Repeat("a", 33)} {
		br.StateStore.SetMembership(testGeneral, id.NewUserID(name, "example.org"), event.MembershipJoin)
	}

	tests := []struct {
		name     string
		portal   *Portal
		user     *discordgo.User
		expected []id.UserID
	}{
		{"An account of that name in the room", general, discordUser("7001", "zarlo"),
			[]id.UserID{ghost("7001"), "@zarlo:example.org"}},
		{"Someone the bridge never saw write", general, discordUser("7003", "lurker"),
			[]id.UserID{ghost("7003"), "@lurker:example.org"}},
		{"A name with a dot", general, discordUser("7020", "matrix.only"),
			[]id.UserID{ghost("7020"), "@matrix.only:example.org"}},
		{"No account of that name", general, discordUser("8001", "discord.alone"), []id.UserID{ghost("8001")}},
		{"An account of that name in another room", general, discordUser("7004", "elsewhere"), []id.UserID{ghost("7004")}},
		{"The same account, mentioned in its room", testPortal(br, "100", testNews), discordUser("7004", "elsewhere"),
			[]id.UserID{ghost("7004"), "@elsewhere:example.org"}},
		{"An account that was only invited", general, discordUser("7011", "invited"), []id.UserID{ghost("7011")}},
		{"An account that left", general, discordUser("7012", "left"), []id.UserID{ghost("7012")}},
		{"An account that was banned", general, discordUser("7013", "banned"), []id.UserID{ghost("7013")}},
		{"A bot that has the name of an account", general,
			&discordgo.User{ID: "9001", Username: "taken.by.a.bot", Discriminator: "0", Bot: true}, []id.UserID{ghost("9001")}},
		{"An old name with four digits", general,
			&discordgo.User{ID: "9002", Username: "zarlo", Discriminator: "1234"}, []id.UserID{ghost("9002")}},
		{"A name without the discriminator field", general,
			&discordgo.User{ID: "7001", Username: "zarlo"}, []id.UserID{ghost("7001"), "@zarlo:example.org"}},
		{"A name that is the ghost of someone else", general, discordUser("9003", "discord_8002"), []id.UserID{ghost("9003")}},
		{"A name that is the bridge's bot", general, discordUser("9004", "discordbot"), []id.UserID{ghost("9004")}},
		{"A name in capitals, which Discord no longer gives", general, discordUser("9005", "Zarlo"), []id.UserID{ghost("9005")}},
		{"A name of one character", general, discordUser("9006", "a"), []id.UserID{ghost("9006")}},
		{"A name of 32 characters", general, discordUser("9009", strings.Repeat("b", 32)),
			[]id.UserID{id.UserID("@" + strings.Repeat("b", 32) + ":example.org"), ghost("9009")}},
		{"A name of 33 characters", general, discordUser("9010", strings.Repeat("a", 33)), []id.UserID{ghost("9010")}},
		{"A name with a character Discord does not allow", general, discordUser("9007", "with-dash"), []id.UserID{ghost("9007")}},
		{"A name that would end the server's name", general, discordUser("9008", "zarlo:other.org"), []id.UserID{ghost("9008")}},
		{"A direct message", testPortal(br, "", testGeneral), discordUser("7001", "zarlo"), []id.UserID{ghost("7001")}},
		{"A channel without a room", testPortal(br, "100", ""), discordUser("7001", "zarlo"), []id.UserID{ghost("7001")}},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			assert.Equal(t, test.expected, mentioned(test.portal, test.user))
		})
	}
	t.Run("Several people, sorted, each once", func(t *testing.T) {
		assert.Equal(t, []id.UserID{ghost("7001"), ghost("7002"), ghost("8001"), "@soultron17:example.org", "@zarlo:example.org"},
			mentioned(general, discordUser("7002", "soultron17"), discordUser("7001", "zarlo"),
				discordUser("8001", "discord.alone"), discordUser("7001", "zarlo")))
	})
	t.Run("Everyone", func(t *testing.T) {
		mentions := general.convertDiscordMentions(&discordgo.Message{MentionEveryone: true}, false)
		assert.True(t, mentions.Room)
		assert.Empty(t, mentions.UserIDs)
	})
	t.Run("Discord is never asked in this direction", func(t *testing.T) {
		assert.Empty(t, discord.questions())
	})
	t.Run("A lookup that panics costs nothing", func(t *testing.T) {
		n := cosmosNamesakes
		joined := n.joined
		n.joined = func(id.RoomID, id.UserID) bool { panic("the database is gone") }
		defer func() { n.joined = joined }()
		assert.Equal(t, []id.UserID{ghost("7001")}, mentioned(general, discordUser("7001", "zarlo")))
	})
	t.Run("No user", func(t *testing.T) {
		assert.Nil(t, general.namesakeAccounts(nil))
		assert.Nil(t, (*Portal)(nil).namesakeAccounts(discordUser("7001", "zarlo")))
		assert.Nil(t, (&Portal{bridge: br}).namesakeAccounts(discordUser("7001", "zarlo")))
	})
	t.Run("Off, mentions are upstream's", func(t *testing.T) {
		n := cosmosNamesakes
		cosmosNamesakes = nil
		defer func() { cosmosNamesakes = n }()
		assert.Equal(t, []id.UserID{ghost("7001")}, mentioned(general, discordUser("7001", "zarlo")))
	})
}

// --- Matrix to Discord -----------------------------------------------------

func pillOf(account, label string) string {
	return `<a href="https://matrix.to/#/` + account + `">` + label + `</a>`
}

// toDiscord is what a formatted Matrix message becomes: the text, and the
// users Discord may notify. mentions nil is a message without m.mentions.
func toDiscord(portal *Portal, html string, mentions []id.UserID) (string, []string) {
	content := &event.MessageEventContent{MsgType: event.MsgText, Body: "unused", Format: event.FormatHTML, FormattedBody: html}
	if mentions != nil {
		content.Mentions = &event.Mentions{UserIDs: mentions}
	}
	text, allowed := portal.parseMatrixHTML(content, nil)
	return text, allowed.Users
}

func TestMatrixMentionOfANamesake(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	long33 := id.UserID("@" + strings.Repeat("a", 33) + ":example.org")
	br.StateStore.SetMembership(testGeneral, long33, event.MembershipJoin)
	discord.set(func(d *fakeDiscord) { d.members[strings.Repeat("a", 33)] = "7033" })
	everyone := []id.UserID{
		"@zarlo:example.org", "@soultron17:example.org", "@lurker:example.org", "@matrix.only:example.org",
		"@gone.away:example.org", "@elsewhere:example.org", "@zarlo:other.org", "@discordbot:example.org",
		"@discord_8001:example.org", "@a:example.org", "@with-dash:example.org", "@Zarlo:example.org",
		"@invited:example.org", "@left:example.org", "@banned:example.org", long33,
	}
	tests := []struct {
		name     string
		portal   *Portal
		html     string
		mentions []id.UserID
		text     string
		notified []string
		asked    []string
	}{
		{"An account whose name a member of the guild has", general,
			"hello " + pillOf("@zarlo:example.org", "Zarlo") + "!", everyone,
			"hello <@7001>!", []string{"7001"}, []string{"100/zarlo"}},
		{"Someone the bridge never saw write", general,
			pillOf("@lurker:example.org", "Lurker"), everyone, "<@7003>", []string{"7003"}, []string{"100/lurker"}},
		{"A pill the message does not mention", general,
			"hello " + pillOf("@zarlo:example.org", "Zarlo"), []id.UserID{}, "hello Zarlo", []string{}, nil},
		{"A pill beside the mention of someone else", general,
			pillOf("@zarlo:example.org", "Zarlo") + " " + pillOf("@soultron17:example.org", "Soul"),
			[]id.UserID{"@soultron17:example.org"}, "Zarlo <@7002>", []string{"7002"}, []string{"100/soultron17"}},
		{"A message without m.mentions, as upstream treats a ghost", general,
			pillOf("@zarlo:example.org", "Zarlo"), nil, "<@7001>", []string{"7001"}, []string{"100/zarlo"}},
		{"A ghost, which upstream converts", general,
			pillOf("@discord_8001:example.org", "Someone"), everyone, "<@8001>", []string{"8001"}, nil},
		{"A ghost and its namesake account", general,
			pillOf("@discord_7001:example.org", "zarlo") + " " + pillOf("@zarlo:example.org", "Zarlo"),
			append([]id.UserID{"@discord_7001:example.org"}, everyone...), "<@7001> <@7001>", []string{"7001"}, []string{"100/zarlo"}},
		{"An account nobody on Discord has the name of", general,
			pillOf("@matrix.only:example.org", "Matrix Only"), everyone, "Matrix Only", []string{}, []string{"100/matrix.only"}},
		{"An account whose namesake left Discord", general,
			pillOf("@gone.away:example.org", "Gone"), everyone, "Gone", []string{}, []string{"100/gone.away"}},
		{"An account that is not in the room", general,
			pillOf("@elsewhere:example.org", "Elsewhere"), everyone, "Elsewhere", []string{}, nil},
		{"The same account, in its room", testPortal(br, "100", testNews),
			pillOf("@elsewhere:example.org", "Elsewhere"), everyone, "<@7004>", []string{"7004"}, []string{"100/elsewhere"}},
		{"An account that was only invited", general, pillOf("@invited:example.org", "Invited"), everyone, "Invited", []string{}, nil},
		{"An account that left", general, pillOf("@left:example.org", "Left"), everyone, "Left", []string{}, nil},
		{"An account that was banned", general, pillOf("@banned:example.org", "Banned"), everyone, "Banned", []string{}, nil},
		{"An account of another server", general,
			pillOf("@zarlo:other.org", "Other Zarlo"), everyone, "Other Zarlo", []string{}, nil},
		{"The bridge's bot", general, pillOf("@discordbot:example.org", "Discord bridge bot"), everyone, "Discord bridge bot", []string{}, nil},
		{"A name of one character", general, pillOf("@a:example.org", "A"), everyone, "A", []string{}, nil},
		{"A name with a character Discord does not allow", general,
			pillOf("@with-dash:example.org", "Dash"), everyone, "Dash", []string{}, nil},
		{"A name in capitals", general, pillOf("@Zarlo:example.org", "Zarlo"), everyone, "Zarlo", []string{}, nil},
		{"An address with percent signs", general,
			pillOf("%40zarlo%3Aexample.org", "Zarlo"), everyone, "<@7001>", []string{"7001"}, []string{"100/zarlo"}},
		{"A matrix: address", general,
			`<a href="matrix:u/zarlo:example.org">Zarlo</a>`, everyone, "<@7001>", []string{"7001"}, []string{"100/zarlo"}},
		{"A display name with markdown in it", general,
			pillOf("@matrix.only:example.org", "*Matrix* _Only_"), everyone, `\*Matrix\* \_Only\_`, []string{}, []string{"100/matrix.only"}},
		{"In the quote above a reply", general,
			"<mx-reply><blockquote>" + pillOf("@zarlo:example.org", "Zarlo") + " said</blockquote></mx-reply>yes", everyone,
			"> Zarlo saidyes", []string{}, nil},
		{"A direct message", testPortal(br, "", testGeneral), pillOf("@zarlo:example.org", "Zarlo"), everyone, "Zarlo", []string{}, nil},
		{"A channel without a room", testPortal(br, "100", ""), pillOf("@zarlo:example.org", "Zarlo"), everyone, "Zarlo", []string{}, nil},
		{"A name of 33 characters, one more than Discord allows", general,
			pillOf("@"+strings.Repeat("a", 33)+":example.org", "Long"), everyone, "Long", []string{}, nil},
		{"Several people and the text between them", general,
			"a " + pillOf("@zarlo:example.org", "Zarlo") + " b " + pillOf("@discord_8001:example.org", "Someone") + " c " +
				pillOf("@matrix.only:example.org", "Matrix Only") + " d " + pillOf("@soultron17:example.org", "Soul") + " e " +
				pillOf("@zarlo:example.org", "Zarlo") + " f", everyone,
			"a <@7001> b <@8001> c Matrix Only d <@7002> e <@7001> f", []string{"7001", "8001", "7002"},
			[]string{"100/zarlo", "100/matrix.only", "100/soultron17"}},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			forgetMembers(n)
			discord.questions()
			text, notified := toDiscord(test.portal, test.html, test.mentions)
			assert.Equal(t, test.text, text)
			assert.Equal(t, test.notified, notified)
			assert.Equal(t, test.asked, discord.questions())
		})
	}
	t.Run("An account logged in to the bridge keeps the Discord user it logged in as", func(t *testing.T) {
		// Upstream's own way of knowing who is who comes first
		user := br.DB.User.New()
		user.MXID = "@logged.in:example.org"
		user.DiscordID = "5555"
		user.Insert()
		br.StateStore.SetMembership(testGeneral, user.MXID, event.MembershipJoin)
		discord.set(func(d *fakeDiscord) { d.members["logged.in"] = "7777" })
		forgetMembers(n)
		discord.questions()
		text, notified := toDiscord(general, pillOf("@logged.in:example.org", "Logged In"), []id.UserID{"@logged.in:example.org"})
		assert.Equal(t, "<@5555>", text)
		assert.Equal(t, []string{"5555"}, notified)
		assert.Empty(t, discord.questions())
	})
	t.Run("An answer is remembered", func(t *testing.T) {
		forgetMembers(n)
		discord.questions()
		for range 5 {
			text, _ := toDiscord(general, pillOf("@zarlo:example.org", "Zarlo")+" "+pillOf("@matrix.only:example.org", "M"), everyone)
			assert.Equal(t, "<@7001> M", text)
		}
		assert.Equal(t, []string{"100/zarlo", "100/matrix.only"}, discord.questions())
	})
	t.Run("An answer that is not an id is not written", func(t *testing.T) {
		forgetMembers(n)
		discord.set(func(d *fakeDiscord) { d.members["lurker"] = "7003> @everyone <@1" })
		defer discord.set(func(d *fakeDiscord) { d.members["lurker"] = "7003" })
		text, notified := toDiscord(general, pillOf("@lurker:example.org", "Lurker"), everyone)
		assert.Equal(t, "Lurker", text)
		assert.Empty(t, notified)
	})
	t.Run("A plain text is never a mention", func(t *testing.T) {
		forgetMembers(n)
		discord.questions()
		text, allowed := general.parseMatrixHTML(&event.MessageEventContent{
			MsgType: event.MsgText, Body: "@zarlo:example.org and https://matrix.to/#/@zarlo:example.org",
			Mentions: &event.Mentions{UserIDs: everyone},
		}, nil)
		assert.Equal(t, "@zarlo:example.org and https://matrix.to/#/@zarlo:example.org", text)
		assert.Empty(t, allowed.Users)
		assert.Empty(t, discord.questions())
	})
	t.Run("A lookup that panics costs nothing", func(t *testing.T) {
		forgetMembers(n)
		joined := n.joined
		n.joined = func(id.RoomID, id.UserID) bool { panic("the database is gone") }
		defer func() { n.joined = joined }()
		text, notified := toDiscord(general, "a "+pillOf("@zarlo:example.org", "Zarlo")+" b", everyone)
		assert.Equal(t, "a Zarlo b", text)
		assert.Empty(t, notified)
	})
	t.Run("Off, mentions are upstream's", func(t *testing.T) {
		matrixHTMLParser.PillConverter = br.pillConverter
		defer func() { matrixHTMLParser.PillConverter = n.convertPill }()
		forgetMembers(n)
		discord.questions()
		text, notified := toDiscord(general, pillOf("@zarlo:example.org", "Zarlo")+" "+pillOf("@discord_8001:example.org", "S"), everyone)
		assert.Equal(t, "Zarlo <@8001>", text)
		assert.Equal(t, []string{"8001"}, notified)
		assert.Empty(t, discord.questions())
	})
}

// With the matching on, a message is upstream's own with the mentions of
// namesakes put in, and nothing else: the text between the pills, the pills
// upstream converts and the list of who may be notified.
func TestOnlyMentionsOfNamesakesChange(t *testing.T) {
	n, br, _ := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	// Each pill with the mention it becomes when the message mentions it.
	// The labels are words nothing else in the texts can produce.
	type pill struct {
		account id.UserID
		label   string
		mention string // "" when the pill stays a label
		ours    bool   // converted by mentions.go, not by upstream
	}
	pills := []pill{
		{"@zarlo:example.org", "«zarlo»", "7001", true},
		{"@soultron17:example.org", "«soul»", "7002", true},
		{"@lurker:example.org", "«lurker»", "7003", true},
		{"@discord_8001:example.org", "«ghost one»", "8001", false},
		{"@discord_8002:example.org", "«ghost two»", "8002", false},
		{"@matrix.only:example.org", "«matrix only»", "", false},
		{"@gone.away:example.org", "«gone»", "", false},
		{"@elsewhere:example.org", "«elsewhere»", "", false},
		{"@zarlo:other.org", "«other zarlo»", "", false},
		{"@with-dash:example.org", "«dash»", "", false},
		{"@discordbot:example.org", "«bot»", "", false},
	}
	words := []string{
		"hello", "world", "é", "日本", "x_y", "*", "**", "__", "~~", "||", "`", "> ", "# ", "- ", "(", ")", "[", "]",
		`\`, "&amp;", "&lt;", "&gt;", "&quot;", ";", ":", ",", "'", ".", "!", "?", "@", "@zarlo", "@zarlo:example.org",
		"<b>bold</b>", "<i>it</i>", "<code>@zarlo:example.org</code>", "<br>", "<blockquote>quote</blockquote>",
		`<a href="https://example.com/@zarlo:example.org">link</a>`, "https://matrix.to/#/@zarlo:example.org",
		`<a href="https://matrix.to/#/!general:example.org">!general:example.org</a>`, "<@7001>", "@everyone",
		// The quote some clients repeat above a reply: its pill stays a name
		"<mx-reply><blockquote>" + pillOf("@zarlo:example.org", "«quoted»") + " said</blockquote></mx-reply>",
	}
	glue := []string{" ", " ", " ", "", "\n", "<br>"}
	random := rand.New(rand.NewSource(3))
	converted := 0
	for range 4000 {
		// Who the message mentions: everyone, nobody, some, or no m.mentions
		var mentions []id.UserID
		switch random.Intn(4) {
		case 0:
			for _, p := range pills {
				mentions = append(mentions, p.account)
			}
		case 1:
			mentions = []id.UserID{}
		case 2:
			mentions = []id.UserID{}
			for _, p := range pills {
				if random.Intn(2) == 0 {
					mentions = append(mentions, p.account)
				}
			}
		}
		named := func(account id.UserID) bool {
			if mentions == nil {
				return true
			}
			for _, mentioned := range mentions {
				if mentioned == account {
					return true
				}
			}
			return false
		}
		var html strings.Builder
		var expected []string // who may be notified, in the order of the text
		restore := map[string]string{}
		for range 1 + random.Intn(8) {
			html.WriteString(glue[random.Intn(len(glue))])
			if random.Intn(2) == 0 {
				html.WriteString(words[random.Intn(len(words))])
				continue
			}
			p := pills[random.Intn(len(pills))]
			html.WriteString(pillOf(string(p.account), p.label))
			if p.mention != "" && named(p.account) {
				expected = appendIfNotContains(expected, p.mention)
				if p.ours {
					restore["<@"+p.mention+">"] = p.label
				}
			}
		}
		input := html.String()

		forgetMembers(n)
		text, notified := toDiscord(general, input, mentions)
		matrixHTMLParser.PillConverter = br.pillConverter
		upstream, upstreamNotified := toDiscord(general, input, mentions)
		matrixHTMLParser.PillConverter = n.convertPill

		// The words hold "<@7001>" as text: only what stands where a
		// namesake's label stood is put back
		restored := text
		for mention, label := range restore {
			restored = strings.ReplaceAll(restored, mention, label)
		}
		withLabels := upstream
		for mention, label := range restore {
			withLabels = strings.ReplaceAll(withLabels, mention, label)
		}
		if !assert.Equal(t, withLabels, restored, "%q gave %q, upstream %q", input, text, upstream) {
			return
		}
		if expected == nil {
			expected = []string{}
		}
		if !assert.Equal(t, expected, notified, "%q, mentions %v", input, mentions) {
			return
		}
		for _, userID := range upstreamNotified {
			if !assert.Contains(t, notified, userID, "%q", input) {
				return
			}
		}
		if text != upstream {
			converted++
		}
	}
	// The texts must exercise the matching, not only its absence
	assert.Greater(t, converted, 800)
	assert.False(t, membersPaused(n), "Discord answered throughout")
}

// --- What a review found ---------------------------------------------------

// wireToDiscord is toDiscord for an event content as it comes over the wire.
func wireToDiscord(t *testing.T, portal *Portal, html, mentions string) (string, []string) {
	body, err := json.Marshal(html)
	require.NoError(t, err)
	raw := `{"msgtype":"m.text","body":"x","format":"org.matrix.custom.html","formatted_body":` + string(body)
	if mentions != "" {
		raw += `,"m.mentions":` + mentions
	}
	var content event.MessageEventContent
	require.NoError(t, json.Unmarshal([]byte(raw+"}"), &content))
	text, allowed := portal.parseMatrixHTML(&content, nil)
	return text, allowed.Users
}

// A message that has m.mentions notifies who its list names and nobody else.
// Clients send an m.mentions without a list with every message that mentions
// nobody, and Go reads that as a nil list, which upstream takes for a message
// without m.mentions: a ghost's pill in it is a mention upstream. A namesake's
// is not.
func TestMatrixMentionsAsTheyComeOverTheWire(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	html := "hi " + pillOf("@zarlo:example.org", "Zarlo") + " and " + pillOf("@discord_8001:example.org", "Ghost")
	tests := []struct {
		name, mentions, text string
		notified             []string
	}{
		{"No m.mentions, as upstream treats a ghost", "", "hi <@7001> and <@8001>", []string{"7001", "8001"}},
		{"A null m.mentions", "null", "hi <@7001> and <@8001>", []string{"7001", "8001"}},
		{"An m.mentions without a list", "{}", "hi Zarlo and <@8001>", []string{"8001"}},
		{"The room and no list", `{"room":true}`, "hi Zarlo and <@8001>", []string{"8001"}},
		{"A null list", `{"user_ids":null}`, "hi Zarlo and <@8001>", []string{"8001"}},
		{"An empty list", `{"user_ids":[]}`, "hi Zarlo and Ghost", []string{}},
		{"A list that names the account", `{"user_ids":["@zarlo:example.org"]}`, "hi <@7001> and Ghost", []string{"7001"}},
		{"A list that names someone else", `{"user_ids":["@soultron17:example.org"]}`, "hi Zarlo and Ghost", []string{}},
		{"A list that names it in capitals", `{"user_ids":["@Zarlo:example.org","@zarlo:Example.org"," @zarlo:example.org"]}`,
			"hi Zarlo and Ghost", []string{}},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			forgetMembers(n)
			discord.questions()
			text, notified := wireToDiscord(t, general, html, test.mentions)
			assert.Equal(t, test.text, text)
			assert.Equal(t, test.notified, notified)
			// What upstream does with the ghost's pill is upstream's
			matrixHTMLParser.PillConverter = br.pillConverter
			upstream, upstreamNotified := wireToDiscord(t, general, html, test.mentions)
			matrixHTMLParser.PillConverter = n.convertPill
			assert.Equal(t, upstream, strings.ReplaceAll(text, "<@7001>", "Zarlo"))
			for _, userID := range upstreamNotified {
				assert.Contains(t, notified, userID)
			}
		})
	}
}

// Discord reads no mention inside code: a pill there stays the name it was,
// where a mention would show as a raw id and notify nobody.
func TestMatrixMentionInsideCode(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	pill := pillOf("@zarlo:example.org", "Zarlo")
	for _, html := range []string{
		"<code>" + pill + "</code>",
		"see <code>ping " + pill + " now</code> and " + pillOf("@soultron17:example.org", "Soul"),
		"<pre><code>" + pill + "</code></pre>",
		"<pre>" + pill + "</pre>",
		"<pre><code class=\"language-go\">a\n" + pill + "\nb</code></pre>after " + pillOf("@soultron17:example.org", "Soul"),
		"<b><code><i>" + pill + "</i></code></b>",
	} {
		forgetMembers(n)
		discord.questions()
		text, notified := toDiscord(general, html, []id.UserID{"@zarlo:example.org", "@soultron17:example.org"})
		matrixHTMLParser.PillConverter = br.pillConverter
		upstream, _ := toDiscord(general, html, []id.UserID{"@zarlo:example.org", "@soultron17:example.org"})
		matrixHTMLParser.PillConverter = n.convertPill
		assert.NotContains(t, text, "7001", "%q", html)
		assert.NotContains(t, notified, "7001", "%q", html)
		assert.Equal(t, upstream, strings.ReplaceAll(text, "<@7002>", "Soul"), "%q", html)
		assert.NotContains(t, discord.questions(), "100/zarlo", "%q", html)
		// The pill outside the code is still a mention
		if strings.Contains(html, "soultron17") {
			assert.Contains(t, text, "<@7002>", "%q", html)
			assert.Equal(t, []string{"7002"}, notified, "%q", html)
		}
	}
}

// Discord refuses a message of more than 2000 characters, whole. A mention
// is longer than most display names, so a message that fits as upstream
// writes it must still fit, or go as upstream writes it.
func TestALongMessageStillFits(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	// Ids as Discord gives them today: 19 digits
	discord.set(func(d *fakeDiscord) {
		d.members["zarlo"], d.members["soultron17"] = "1234567890123456789", "1234567890123456780"
	})
	mentions := []id.UserID{"@zarlo:example.org", "@soultron17:example.org", "@discord_8001:example.org"}
	units := func(text string) int { return len(utf16.Encode([]rune(text))) }
	both := func(html string) (text string, notified []string, upstream string, upstreamNotified []string) {
		forgetMembers(n)
		text, notified = toDiscord(general, html, mentions)
		matrixHTMLParser.PillConverter = br.pillConverter
		upstream, upstreamNotified = toDiscord(general, html, mentions)
		matrixHTMLParser.PillConverter = n.convertPill
		return
	}
	pills := pillOf("@zarlo:example.org", "Zarlo") + " and " + pillOf("@soultron17:example.org", "Soul") +
		" and " + pillOf("@discord_8001:example.org", "Ghost")

	// The message the review made: 1994 characters as upstream writes it
	text, notified, upstream, upstreamNotified := both(strings.Repeat("word ", 394) + pills)
	require.LessOrEqual(t, units(upstream), 2000, "the message fits as upstream writes it")
	assert.Equal(t, upstream, text, "it goes as upstream writes it")
	assert.Equal(t, upstreamNotified, notified)
	assert.Equal(t, []string{"8001"}, notified)

	// Around the limit, one character at a time, with characters that count
	// for two and one that gets a variation selector added. The two mentions
	// are 35 characters longer than the names they replace.
	const tail = " Zarlo and Soul and <@8001>"
	const growth = len("<@1234567890123456789>")*2 - len("Zarlo") - len("Soul")
	converted, kept := 0, 0
	for _, filler := range []string{"x", "é", "😀", "❤"} {
		each := units(variationselector.FullyQualify(filler))
		for length := 1900; length <= 2040; length++ {
			pad := length - len(tail)
			html := strings.Repeat(filler, pad/each) + strings.Repeat("y", pad%each) + " " + pills
			text, notified, upstream, upstreamNotified = both(html)
			if !assert.Equal(t, length, units(upstream), "what upstream writes for %q", filler) {
				return
			}
			if text == upstream {
				kept++
				if !assert.Greater(t, length+growth, 1998, "%d of %q fits with its mentions", length, filler) ||
					!assert.Equal(t, upstreamNotified, notified, "%d of %q", length, filler) {
					return
				}
				continue
			}
			converted++
			// Two characters are kept for the underscores of an emote
			if !assert.Equal(t, length+growth, units(text), "%d of %q", length, filler) ||
				!assert.LessOrEqual(t, units(text), 1998, "%d of %q", length, filler) ||
				!assert.Equal(t, []string{"1234567890123456789", "1234567890123456780", "8001"}, notified) {
				return
			}
		}
	}
	// 1963 characters as upstream writes them are the last that fit
	assert.Equal(t, 4*(1963-1900+1), converted, "short enough, the mentions are made")
	assert.Equal(t, 4*(2040-1963), kept, "too long with them, the message is upstream's")
}

// One message waits for Discord no longer than the budget, all its mentions
// together, even when a new window of questions opens while it is converted.
func TestOneMessageWaitsOnce(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	n.members.budget = 300 * time.Millisecond
	var html strings.Builder
	var mentions []id.UserID
	for i := range 8 {
		account := id.UserID(fmt.Sprintf("@member%02d:example.org", i))
		br.StateStore.SetMembership(testGeneral, account, event.MembershipJoin)
		discord.set(func(d *fakeDiscord) { d.members[fmt.Sprintf("member%02d", i)] = fmt.Sprintf("60%02d", i) })
		mentions = append(mentions, account)
		html.WriteString(pillOf(string(account), fmt.Sprintf("M%02d", i)) + " ")
	}
	// Each question takes 200 ms, and a new window opens after each: the
	// window's own count of time and of questions starts again every time
	var asked atomic.Int32
	n.members.search = func(guildID, username string) (string, error) {
		asked.Add(1)
		time.Sleep(200 * time.Millisecond)
		n.members.lock.Lock()
		n.members.windowEnd = time.Time{}
		n.members.lock.Unlock()
		return discord.search(guildID, username)
	}
	start := time.Now()
	text, notified := toDiscord(general, html.String(), mentions)
	// 300 ms: one answer, then a question that finds 100 ms left. Eight
	// questions of 200 ms would be 1.6 s.
	assert.LessOrEqual(t, asked.Load(), int32(2))
	assert.LessOrEqual(t, len(notified), 1)
	assert.Less(t, time.Since(start), 1400*time.Millisecond)
	assert.True(t, membersPaused(n))
	assert.Equal(t, 8-len(notified), strings.Count(text, "M"))

	// A deadline that has passed asks nothing. Another Discord than the one
	// above, whose last answer is still on its way.
	other := &fakeDiscord{members: map[string]string{"zarlo": "7001"}}
	g := &guildMembers{search: other.search, budget: time.Hour, log: zerolog.Nop()}
	found, ok := g.findBefore("100", "zarlo", time.Now().Add(-time.Millisecond))
	assert.False(t, ok)
	assert.Empty(t, found)
	time.Sleep(150 * time.Millisecond)
	assert.Empty(t, other.questions())
	assert.True(t, g.paused())
	// What is remembered needs no time
	g = &guildMembers{search: other.search, budget: time.Hour, log: zerolog.Nop()}
	g.find("100", "zarlo")
	found, ok = g.findBefore("100", "zarlo", time.Now().Add(-time.Millisecond))
	assert.True(t, ok)
	assert.Equal(t, "7001", found)
}

// --- Asking Discord --------------------------------------------------------

func TestDiscordIsNotAskedAfterAFailure(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	everyone := []id.UserID{"@zarlo:example.org", "@soultron17:example.org", "@lurker:example.org"}
	discord.set(func(d *fakeDiscord) { d.fail = errors.New("HTTP 429 Too Many Requests") })

	text, notified := toDiscord(general, pillOf("@zarlo:example.org", "Zarlo")+" "+pillOf("@soultron17:example.org", "Soul"), everyone)
	assert.Equal(t, "Zarlo Soul", text)
	assert.Empty(t, notified)
	assert.Equal(t, []string{"100/zarlo"}, discord.questions(), "one failure and Discord is left alone")
	assert.True(t, membersPaused(n))

	// It works again, and is still not asked until the pause is over
	discord.set(func(d *fakeDiscord) { d.fail = nil })
	text, _ = toDiscord(general, pillOf("@lurker:example.org", "Lurker"), everyone)
	assert.Equal(t, "Lurker", text)
	assert.Empty(t, discord.questions())
	// Upstream's own mentions do not wait for any of this
	text, notified = toDiscord(general, pillOf("@discord_8001:example.org", "Someone"), []id.UserID{"@discord_8001:example.org"})
	assert.Equal(t, "<@8001>", text)
	assert.Equal(t, []string{"8001"}, notified)

	// A failure is not remembered as "nobody has that name": once the pause
	// is over, the same name is asked again
	n.members.forget(false)
	text, _ = toDiscord(general, pillOf("@zarlo:example.org", "Zarlo"), everyone)
	assert.Equal(t, "<@7001>", text)
	assert.Equal(t, []string{"100/zarlo"}, discord.questions())
}

// The message waits for Discord no longer than the window's time, whatever
// keeps the search: Discord's client sleeps on a rate limit before it sends.
// The margins are wide: these tests run in the image's build, beside a
// running stack.
func TestDiscordThatDoesNotAnswerInTime(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	n.members.budget = 100 * time.Millisecond
	discord.set(func(d *fakeDiscord) { d.delay = 1500 * time.Millisecond })

	start := time.Now()
	text, notified := toDiscord(general, "a "+pillOf("@zarlo:example.org", "Zarlo")+" b "+pillOf("@lurker:example.org", "Lurker"),
		[]id.UserID{"@zarlo:example.org", "@lurker:example.org"})
	assert.Less(t, time.Since(start), 1200*time.Millisecond, "the message did not wait for the answer")
	assert.Equal(t, "a Zarlo b Lurker", text)
	assert.Empty(t, notified)
	assert.Equal(t, []string{"100/zarlo"}, discord.questions())
	assert.True(t, membersPaused(n))

	// The answer came after the message left: it is kept for the next one
	require.Eventually(t, func() bool {
		n.members.lock.Lock()
		defer n.members.lock.Unlock()
		return n.members.answers["100/zarlo"].discordID == "7001"
	}, 10*time.Second, 20*time.Millisecond)
	discord.set(func(d *fakeDiscord) { d.delay = 0 })
	text, _ = toDiscord(general, pillOf("@zarlo:example.org", "Zarlo"), []id.UserID{"@zarlo:example.org"})
	assert.Equal(t, "<@7001>", text)
	assert.Empty(t, discord.questions(), "remembered, and Discord is still left alone")
}

// A late failure is not kept as an answer.
func TestALateFailureIsNotRemembered(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	n.members.budget = 50 * time.Millisecond
	released := make(chan struct{})
	var failing atomic.Bool
	failing.Store(true)
	n.members.search = func(guildID, username string) (string, error) {
		if !failing.Load() {
			return discord.search(guildID, username)
		}
		select {
		case <-released:
		case <-time.After(8 * time.Second):
		}
		return "", errors.New("HTTP 500")
	}
	text, _ := toDiscord(general, pillOf("@zarlo:example.org", "Zarlo"), []id.UserID{"@zarlo:example.org"})
	assert.Equal(t, "Zarlo", text)
	close(released)
	time.Sleep(100 * time.Millisecond)
	n.members.lock.Lock()
	_, remembered := n.members.answers["100/zarlo"]
	n.members.lock.Unlock()
	assert.False(t, remembered)
	failing.Store(false)
	n.members.forget(false)
	text, _ = toDiscord(general, pillOf("@zarlo:example.org", "Zarlo"), []id.UserID{"@zarlo:example.org"})
	assert.Equal(t, "<@7001>", text)
}

// A Discord that answers, but slowly, fails no question. The time its
// answers take is counted, and it is not asked once they have cost the
// window's time. How many answers that takes depends on the machine: the
// counts are bounds, and the exact rule is tested without a clock below.
func TestDiscordThatAnswersSlowly(t *testing.T) {
	n, br, discord := newTestNamesakes(t)
	general := testPortal(br, "100", testGeneral)
	n.members.budget = 250 * time.Millisecond
	discord.set(func(d *fakeDiscord) {
		d.delay = 100 * time.Millisecond
		for i := range 40 {
			d.members[fmt.Sprintf("member%02d", i)] = fmt.Sprintf("60%02d", i)
		}
	})
	var html strings.Builder
	var mentions []id.UserID
	for i := range 40 {
		account := id.UserID(fmt.Sprintf("@member%02d:example.org", i))
		br.StateStore.SetMembership(testGeneral, account, event.MembershipJoin)
		mentions = append(mentions, account)
		html.WriteString(pillOf(string(account), fmt.Sprintf("M%02d", i)) + " ")
	}
	start := time.Now()
	text, notified := toDiscord(general, html.String(), mentions)
	// 250 ms of waiting, whatever the machine adds around it
	assert.Less(t, time.Since(start), 2*time.Second)
	asked := len(discord.questions())
	assert.GreaterOrEqual(t, asked, 1)
	assert.LessOrEqual(t, asked, 3, "the third question finds 50 ms left at most")
	assert.True(t, membersPaused(n))
	// The first answers are mentions, in order, and every other pill is the
	// name upstream writes
	assert.LessOrEqual(t, len(notified), asked)
	text += " "
	for i := range 40 {
		mention, label := fmt.Sprintf("<@60%02d>", i), fmt.Sprintf("M%02d", i)
		if i < len(notified) {
			assert.Equal(t, fmt.Sprintf("60%02d", i), notified[i])
			assert.Contains(t, text, mention+" ")
		} else {
			assert.Contains(t, text, label+" ")
			assert.NotContains(t, text, mention)
		}
	}
}

// The rule of guildMembers without a clock: what a window allows.
func TestAWindowOfQuestions(t *testing.T) {
	discord := &fakeDiscord{members: map[string]string{}}
	for i := range 20 {
		discord.members[fmt.Sprintf("name%02d", i)] = fmt.Sprintf("70%02d", i)
	}
	members := func(budget time.Duration) *guildMembers {
		return &guildMembers{search: discord.search, budget: budget, log: zerolog.Nop()}
	}
	ok := memberAnswer{discordID: "7001"}
	t.Run("Five questions, then none", func(t *testing.T) {
		g := members(time.Hour)
		discord.questions()
		for i := range 12 {
			found, has := g.find("100", fmt.Sprintf("name%02d", i))
			assert.Equal(t, i < memberQuestions, has, i)
			if has {
				assert.Equal(t, fmt.Sprintf("70%02d", i), found)
			}
		}
		assert.Len(t, discord.questions(), memberQuestions)
		assert.Equal(t, 5, memberQuestions, "two windows in a row stay within Discord's 10 in 10 seconds")
		assert.True(t, g.paused())
		// What was answered is still known, without a question
		found, has := g.find("100", "name03")
		assert.True(t, has)
		assert.Equal(t, "7003", found)
		assert.Empty(t, discord.questions())
	})
	t.Run("The time of the answers adds up to the budget and no further", func(t *testing.T) {
		g := members(time.Second)
		g.windowEnd = time.Now().Add(memberWindow)
		g.settle("100/a", ok, 400*time.Millisecond)
		g.settle("100/b", ok, 400*time.Millisecond)
		assert.False(t, g.paused(), "0.8 s of a second")
		g.settle("100/c", ok, 200*time.Millisecond)
		assert.True(t, g.paused(), "a second of a second")
		// The answer that used up the time is kept all the same
		assert.Equal(t, "7001", g.answers["100/c"].discordID)
	})
	t.Run("A question waits for what is left of the budget", func(t *testing.T) {
		g := members(10 * time.Second)
		g.windowEnd, g.waited = time.Now().Add(memberWindow), 10*time.Second-100*time.Millisecond
		block := make(chan struct{})
		defer close(block)
		g.search = func(string, string) (string, error) {
			select {
			case <-block:
			case <-time.After(8 * time.Second):
			}
			return "7001", nil
		}
		start := time.Now()
		_, has := g.find("100", "name00")
		assert.False(t, has)
		assert.GreaterOrEqual(t, time.Since(start), 90*time.Millisecond)
		assert.Less(t, time.Since(start), 5*time.Second, "100 ms were left, not the 10 seconds of the budget")
		assert.True(t, g.paused())
	})
	t.Run("No time left, no question", func(t *testing.T) {
		g := members(time.Second)
		g.windowEnd, g.waited = time.Now().Add(memberWindow), time.Second
		discord.questions()
		_, has := g.find("100", "name00")
		assert.False(t, has)
		// A question nobody waits for would still go out, a moment later
		time.Sleep(150 * time.Millisecond)
		assert.Empty(t, discord.questions())
		assert.True(t, g.paused())
	})
	t.Run("The pause lasts a window and ends", func(t *testing.T) {
		g := members(time.Second)
		g.settle("100/a", memberAnswer{err: errors.New("HTTP 500")}, time.Millisecond)
		g.lock.Lock()
		left := time.Until(g.quietUntil)
		g.lock.Unlock()
		assert.Greater(t, left, memberWindow-5*time.Second)
		assert.LessOrEqual(t, left, memberWindow)
		assert.Equal(t, 30*time.Second, memberWindow)
		discord.questions()
		_, has := g.find("100", "name00")
		assert.False(t, has)
		// 30 seconds later
		g.lock.Lock()
		g.quietUntil, g.windowEnd = time.Now().Add(-time.Millisecond), time.Now().Add(-time.Millisecond)
		g.lock.Unlock()
		found, has := g.find("100", "name00")
		assert.True(t, has)
		assert.Equal(t, "7000", found)
		assert.Equal(t, []string{"100/name00"}, discord.questions())
	})
	t.Run("A new window starts from nothing", func(t *testing.T) {
		g := members(time.Second)
		g.windowEnd, g.waited, g.asked = time.Now().Add(-time.Millisecond), 900*time.Millisecond, memberQuestions-1
		for i := range memberQuestions {
			_, has := g.find("100", fmt.Sprintf("name%02d", i))
			assert.True(t, has, i)
		}
		assert.False(t, g.paused())
		g.lock.Lock()
		assert.Equal(t, memberQuestions, g.asked)
		assert.Less(t, g.waited, 900*time.Millisecond)
		g.lock.Unlock()
	})
	t.Run("An answer is used for five minutes and no longer", func(t *testing.T) {
		g := members(time.Hour)
		discord.questions()
		g.find("100", "name00")
		g.lock.Lock()
		kept := time.Until(g.answers["100/name00"].until)
		g.lock.Unlock()
		assert.Greater(t, kept, memberMemory-5*time.Second)
		assert.LessOrEqual(t, kept, memberMemory)
		assert.Equal(t, 5*time.Minute, memberMemory)
		g.find("100", "name00")
		assert.Len(t, discord.questions(), 1)
		// Five minutes later Discord says someone else has the name
		g.lock.Lock()
		g.answers["100/name00"] = memberMemo{discordID: "7000", until: time.Now().Add(-time.Millisecond)}
		g.lock.Unlock()
		discord.set(func(d *fakeDiscord) { d.members["name00"] = "7999" })
		defer discord.set(func(d *fakeDiscord) { d.members["name00"] = "7000" })
		found, has := g.find("100", "name00")
		assert.True(t, has)
		assert.Equal(t, "7999", found)
		assert.Len(t, discord.questions(), 1)
	})
}

func TestMemberLookups(t *testing.T) {
	discord := &fakeDiscord{members: map[string]string{"zarlo": "7001"}}
	members := func() *guildMembers {
		return &guildMembers{search: discord.search, budget: time.Hour, log: zerolog.Nop()}
	}
	t.Run("A search that panics is a failure", func(t *testing.T) {
		g := members()
		discord.set(func(d *fakeDiscord) { d.panics = true })
		defer discord.set(func(d *fakeDiscord) { d.panics = false })
		found, ok := g.find("100", "zarlo")
		assert.False(t, ok)
		assert.Empty(t, found)
		assert.True(t, g.paused())
	})
	t.Run("Guilds are kept apart", func(t *testing.T) {
		g := members()
		discord.questions()
		found, ok := g.find("100", "zarlo")
		assert.True(t, ok)
		assert.Equal(t, "7001", found)
		_, ok = g.find("999", "zarlo")
		assert.False(t, ok)
		assert.Equal(t, []string{"100/zarlo", "999/zarlo"}, discord.questions())
	})
	t.Run("The answers kept are bounded", func(t *testing.T) {
		g := members()
		for i := range memberMemoryMax + 200 {
			g.settle(fmt.Sprintf("100/nobody%04d", i), memberAnswer{}, 0)
			require.LessOrEqual(t, len(g.answers), memberMemoryMax)
		}
		assert.Greater(t, len(g.answers), 100)
	})
	t.Run("Many messages at once", func(t *testing.T) {
		// A name nobody was asked about yet, from 40 messages at the same
		// time: no more questions than a window allows, and no wrong answer
		g := members()
		discord.questions()
		var wait sync.WaitGroup
		var found, wrong atomic.Int32
		for range 40 {
			wait.Add(1)
			go func() {
				defer wait.Done()
				got, ok := g.find("100", "zarlo")
				switch {
				case ok && got == "7001":
					found.Add(1)
				case ok || got != "":
					wrong.Add(1)
				}
			}()
		}
		wait.Wait()
		assert.Zero(t, wrong.Load())
		assert.GreaterOrEqual(t, found.Load(), int32(1))
		assert.LessOrEqual(t, len(discord.questions()), memberQuestions)
		// Once it is known, everyone gets it
		g.forget(false)
		for range 40 {
			wait.Add(1)
			go func() {
				defer wait.Done()
				if got, ok := g.find("100", "zarlo"); !ok || got != "7001" {
					wrong.Add(1)
				}
			}()
		}
		wait.Wait()
		assert.Zero(t, wrong.Load())
		assert.Empty(t, discord.questions())
	})
}

// The search as the running bridge makes it, against a server that answers
// like Discord's GET /guilds/{id}/members/search.
func TestMemberWithUsername(t *testing.T) {
	var requests atomic.Int32
	var answer atomic.Value
	var status atomic.Int32
	var seen sync.Map
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests.Add(1)
		seen.Store("path", r.URL.Path)
		seen.Store("query", r.URL.Query().Encode())
		seen.Store("authorization", r.Header.Get("Authorization"))
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(int(status.Load()))
		_, _ = w.Write([]byte(answer.Load().(string)))
	}))
	defer server.Close()
	previous := discordgo.EndpointGuilds
	discordgo.EndpointGuilds = server.URL + "/guilds/"
	defer func() { discordgo.EndpointGuilds = previous }()
	session, err := discordgo.New("Bot made-up-token")
	require.NoError(t, err)
	ask := func(code int, body, username string) (string, error) {
		requests.Store(0)
		status.Store(int32(code))
		answer.Store(body)
		return memberWithUsername(session, "100", username, 2*time.Second)
	}
	member := func(userID, username, more string) string {
		return `{"user": {"id": "` + userID + `", "username": "` + username + `"` + more + `}, "nick": "zarlo"}`
	}

	found, err := ask(200, "["+member("7009", "zarlo2", `, "discriminator": "0"`)+","+member("7001", "zarlo", `, "discriminator": "0"`)+"]", "zarlo")
	require.NoError(t, err)
	assert.Equal(t, "7001", found, "the member whose username is the name, not one whose name starts with it")
	path, _ := seen.Load("path")
	query, _ := seen.Load("query")
	authorization, _ := seen.Load("authorization")
	assert.Equal(t, "/guilds/100/members/search", path)
	assert.Equal(t, "limit=1000&query=zarlo", query)
	assert.Equal(t, "Bot made-up-token", authorization)

	for name, body := range map[string]string{
		"Nobody":                        "[]",
		"Only names that start with it": "[" + member("7009", "zarlo2", `, "discriminator": "0"`) + "]",
		"A nickname, not the username":  "[" + member("7010", "someone.else", `, "discriminator": "0"`) + "]",
		"A bot of that name":            "[" + member("7011", "zarlo", `, "discriminator": "0", "bot": true`) + "]",
		"An old name with four digits":  "[" + member("7012", "zarlo", `, "discriminator": "4321"`) + "]",
		"A member without a user":       `[{"nick": "zarlo"}]`,
		"A member that is null":         `[null]`,
		"The name in capitals":          "[" + member("7013", "Zarlo", `, "discriminator": "0"`) + "]",
	} {
		found, err = ask(200, body, "zarlo")
		assert.NoError(t, err, name)
		assert.Empty(t, found, name)
	}

	// Too many requests: a failure at once, not a wait and a second request
	start := time.Now()
	found, err = ask(429, `{"message": "You are being rate limited.", "retry_after": 3.0, "global": false}`, "zarlo")
	assert.Error(t, err)
	assert.Empty(t, found)
	assert.Equal(t, int32(1), requests.Load())
	assert.Less(t, time.Since(start), 2500*time.Millisecond, "Discord said to wait 3 seconds")
	// The same for an error of Discord's servers, which its client would retry
	for _, code := range []int{500, 502, 503, 403, 404} {
		found, err = ask(code, `{"message": "no"}`, "zarlo")
		assert.Error(t, err, code)
		assert.Empty(t, found, code)
		assert.Equal(t, int32(1), requests.Load(), code)
	}
	found, err = ask(200, "not json", "zarlo")
	assert.Error(t, err)
	assert.Empty(t, found)
	// A member that is null beside the one looked for
	found, err = ask(200, "[null,"+member("7001", "zarlo", `, "discriminator": "0"`)+"]", "zarlo")
	assert.NoError(t, err)
	assert.Equal(t, "7001", found)
}

// The request is given up after the patience it was given.
func TestMemberWithUsernameGivesUp(t *testing.T) {
	release := make(chan struct{})
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		select {
		case <-release:
		case <-r.Context().Done():
		case <-time.After(8 * time.Second):
		}
		_, _ = w.Write([]byte("[]"))
	}))
	defer server.Close()
	defer close(release)
	previous := discordgo.EndpointGuilds
	discordgo.EndpointGuilds = server.URL + "/guilds/"
	defer func() { discordgo.EndpointGuilds = previous }()
	session, err := discordgo.New("Bot made-up-token")
	require.NoError(t, err)
	start := time.Now()
	found, err := memberWithUsername(session, "100", "zarlo", 100*time.Millisecond)
	assert.Error(t, err)
	assert.Empty(t, found)
	assert.Less(t, time.Since(start), 5*time.Second, "100 ms of patience, and the server never answers")
}

// Who the running bridge searches as: a bot it is connected as, never a
// person's own Discord account.
func TestBotSession(t *testing.T) {
	br := newTestBridge(t)
	assert.Nil(t, br.botSession("100"), "nobody is logged in")
	login := func(account id.UserID, token string, session *discordgo.Session) {
		user := br.DB.User.New()
		user.MXID = account
		user.DiscordToken = token
		user.Insert()
		br.GetUserByMXID(account).Session = session
	}
	// A person, in the guild: never used
	person := &discordgo.Session{IsUser: true, State: discordgo.NewState()}
	require.NoError(t, person.State.GuildAdd(&discordgo.Guild{ID: "100"}))
	login("@person:example.org", "a-person", person)
	assert.Nil(t, br.botSession("100"), "a person's own account is not used")
	login("@offline:example.org", "Bot offline", nil)
	assert.Nil(t, br.botSession("100"), "a bot that is not connected")
	// A bot someone logged in for a server of their own, without any state
	elsewhere := &discordgo.Session{}
	login("@a.member:example.org", "Bot elsewhere", elsewhere)
	assert.Same(t, elsewhere, br.botSession("100"), "the only bot there is")
	// The bot that is in the guild wins, whichever row comes first
	bot := &discordgo.Session{State: discordgo.NewState()}
	require.NoError(t, bot.State.GuildAdd(&discordgo.Guild{ID: "100"}))
	login("@z.cosmosbridge:example.org", "Bot online", bot)
	other := &discordgo.Session{State: discordgo.NewState()}
	require.NoError(t, other.State.GuildAdd(&discordgo.Guild{ID: "999"}))
	login("@b.member:example.org", "Bot other", other)
	assert.Same(t, bot, br.botSession("100"))
	assert.Same(t, other, br.botSession("999"))
	assert.Same(t, elsewhere, br.botSession("555"), "no bot is in that guild: the first one, as before")
}

// What Init installs, on a bridge that is not connected to Discord.
func TestInstallNamesakeMentions(t *testing.T) {
	previous, previousPill := cosmosNamesakes, matrixHTMLParser.PillConverter
	t.Cleanup(func() {
		cosmosNamesakes = previous
		matrixHTMLParser.PillConverter = previousPill
	})
	br := newTestBridge(t)
	// The converter installed before this one, as links.go installs its own:
	// it is the one the matching goes around
	var wrapped []string
	before := func(displayname, mxid, eventID string, ctx format.Context) string {
		wrapped = append(wrapped, mxid)
		return br.pillConverter(displayname, mxid, eventID, ctx)
	}
	matrixHTMLParser.PillConverter = before
	general := testPortal(br, "100", testGeneral)
	br.StateStore.SetMembership(testGeneral, "@zarlo:example.org", event.MembershipJoin)

	cosmosNamesakes = nil
	for _, value := range []string{"", "off", "ON", "On", "1", "true", "yes", " on", "on "} {
		t.Setenv(namesakeMentionsEnv, value)
		br.installNamesakeMentions()
		assert.Nil(t, cosmosNamesakes, "off unless the variable says on: %q", value)
	}
	assert.Nil(t, general.namesakeAccounts(discordUser("7001", "zarlo")))

	// Upstream's pattern for ghosts, compiled at first use without a lock:
	// the install is that first use, before any message loop
	userIDRegex = nil
	t.Setenv(namesakeMentionsEnv, "on")
	br.installNamesakeMentions()
	require.NotNil(t, cosmosNamesakes)
	assert.NotNil(t, userIDRegex)
	assert.Equal(t, "example.org", cosmosNamesakes.domain)
	assert.Equal(t, 2*time.Second, cosmosNamesakes.members.budget)
	assert.Equal(t, memberBudget, cosmosNamesakes.members.budget)
	// The bridge's own state store and its own idea of a ghost
	assert.Equal(t, []id.UserID{"@zarlo:example.org"}, general.namesakeAccounts(discordUser("7001", "zarlo")))
	assert.Nil(t, general.namesakeAccounts(discordUser("7002", "discordbot")))
	assert.Nil(t, general.namesakeAccounts(discordUser("7003", "discord_7001")))
	// No bot is logged in: the search fails, the mention is upstream's
	text, notified := toDiscord(general, pillOf("@zarlo:example.org", "Zarlo")+" "+pillOf("@discord_8001:example.org", "S"),
		[]id.UserID{"@zarlo:example.org", "@discord_8001:example.org"})
	assert.Equal(t, "Zarlo <@8001>", text)
	assert.Equal(t, []string{"8001"}, notified)
	assert.True(t, membersPaused(cosmosNamesakes))
	assert.Equal(t, []string{"@zarlo:example.org", "@discord_8001:example.org"}, wrapped, "through the converter that was installed")
	_, err := br.searchGuildMember("100", "zarlo")
	assert.ErrorIs(t, err, errNoBot)
}
