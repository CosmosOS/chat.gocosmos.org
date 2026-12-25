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
// four calls that links.patch puts into upstream's files.
//
// Channel and message links that cross the bridge point to the other side.
//
// Discord to Matrix: a discord.com/channels address, and a <#id> mention of
// a thread or of a forum post, become a link to the room or to the event.
// Matrix to Discord: a matrix.to address written as plain text, and a link
// to the room of a forum post, become a channel mention or a message link.
// What cannot be resolved is left as it was written.
//
// Channels, threads and messages are read from the bridge's database. Forum
// posts are not bridged by mautrix-discord: the forum mirror answers for
// them when COSMOS_FORUM_LINKS_URL names its API.
//
// All of this runs while a message is being passed on, in a loop that has
// no recover of its own. A lookup that fails therefore leaves the text as it
// was written, and nothing but an address that was looked up is replaced.

package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"html"
	"io"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"strings"
	"sync"
	"time"
	"unicode"
	"unicode/utf8"

	"github.com/rs/zerolog"
	"github.com/yuin/goldmark/ast"
	"github.com/yuin/goldmark/parser"
	"github.com/yuin/goldmark/renderer"
	"github.com/yuin/goldmark/text"
	"github.com/yuin/goldmark/util"
	"maunium.net/go/mautrix/format"
	"maunium.net/go/mautrix/id"

	"go.mau.fi/mautrix-discord/database"
)

// forumLinksEnv names the forum mirror's API, for example http://forum:8090.
// Unset, links to forum posts are left as they are written.
const forumLinksEnv = "COSMOS_FORUM_LINKS_URL"

// cosmosLinks is nil until the bridge starts: nothing is converted, which is
// also how upstream's own tests run.
var cosmosLinks *linkConversion

type linkConversion struct {
	db     *database.Database
	domain string               // the homeserver, given as "via" in the links
	forum  *forumLinks          // nil when the forum mirror is not configured
	pill   format.PillConverter // upstream's converter, for bridged channels
	log    zerolog.Logger
}

// installLinkConversion turns the conversion on. Init calls it once the
// database and upstream's pill converter are set.
func (br *DiscordBridge) installLinkConversion() {
	log := br.ZLog.With().Str("component", "cosmos links").Logger()
	lc := &linkConversion{db: br.DB, domain: br.AS.HomeserverDomain, pill: br.pillConverter, log: log}
	address := strings.TrimRight(os.Getenv(forumLinksEnv), "/")
	if address != "" {
		lc.forum = &forumLinks{
			address: address,
			token:   br.Config.AppService.ASToken,
			domain:  lc.domain,
			client:  &http.Client{Timeout: forumTimeout},
			budget:  forumBudget,
			log:     log,
		}
	}
	cosmosLinks = lc
	matrixHTMLParser.PillConverter = lc.convertPill
	log.Info().Str("domain", lc.domain).Str("forum_links", address).Msg("Channel and message links are converted")
}

// recovered is deferred around a lookup. The database layer panics on a
// query error, and a lookup that fails must never cost the message.
func (lc *linkConversion) recovered(giveUp func()) {
	if err := recover(); err != nil {
		lc.log.Error().Interface("panic", err).Msg("Link lookup failed, the link is left as written")
		giveUp()
	}
}

// --- Discord to Matrix -----------------------------------------------------

// matrixLink is the matrix.to address and the label for a channel, a thread
// or a forum post of a guild, or for one of its messages when messageID is
// set. A message the bridge never carried is not found: its link stays a
// Discord link instead of pointing to the room at large.
func (lc *linkConversion) matrixLink(guildID, channelID, messageID string) (address, label string, ok bool) {
	defer lc.recovered(func() { address, label, ok = "", "", false })
	if !isSnowflake(guildID) || !isSnowflake(channelID) || (messageID != "" && !isSnowflake(messageID)) {
		return "", "", false
	}
	portal := lc.db.Portal.GetByID(database.NewPortalKey(channelID, ""))
	var thread *database.Thread
	if portal == nil {
		// Messages of a thread are in its parent channel's room
		if thread = lc.db.Thread.GetByDiscordID(channelID); thread != nil {
			portal = lc.db.Portal.GetByID(database.NewPortalKey(thread.ParentID, ""))
		}
	}
	if portal == nil {
		if lc.forum == nil {
			return "", "", false
		}
		return lc.forum.matrixLink(guildID, channelID, messageID)
	}
	if portal.GuildID != guildID || !strings.HasPrefix(string(portal.MXID), "!") || portal.Name == "" {
		return "", "", false
	}
	switch {
	case messageID != "":
		msg := lc.db.Message.GetFirstByDiscordID(portal.Key, messageID)
		if msg == nil || !strings.HasPrefix(string(msg.MXID), "$") {
			return "", "", false
		}
		return portal.MXID.EventURI(msg.MXID, lc.domain).MatrixToURL(), portal.Name + " › message", true
	case thread != nil:
		if !strings.HasPrefix(string(thread.RootMXID), "$") {
			return "", "", false
		}
		return portal.MXID.EventURI(thread.RootMXID, lc.domain).MatrixToURL(), portal.Name + " › thread", true
	default:
		return portal.MXID.URI(lc.domain).MatrixToURL(), portal.Name, true
	}
}

func linkHTML(address, label string) string {
	return fmt.Sprintf(`<a href="%s">%s</a>`, html.EscapeString(address), html.EscapeString(label))
}

// mentionedChannelLink is the HTML for a <#id> mention of a channel that has
// no room of its own, a thread or a forum post. Empty when it is neither:
// the mention is then written as upstream does.
func mentionedChannelLink(portal *Portal, channelID string) string {
	if cosmosLinks == nil || portal == nil || portal.Portal == nil || portal.GuildID == "" {
		return ""
	}
	address, label, ok := cosmosLinks.matrixLink(portal.GuildID, channelID, "")
	if !ok {
		return ""
	}
	return linkHTML(address, label)
}

// A discord.com/channels address: guild, channel, and a message or not.
// Addresses of direct messages (@me) are not matched.
var discordChannelLinkRegex = regexp.MustCompile(`https?://(?:(?:canary|ptb|www)\.)?discord(?:app)?\.com/channels/(\d{1,20})/(\d{1,20})(?:/(\d{1,20}))?`)

// startsAddress tells whether an address can start after the text before
// it: at the very start, after white space, or after punctuation that opens
// or separates (a bracket, a quote, a markdown marker). Not inside a word or
// inside another address, and not as the destination of a markdown link,
// "[label](address)".
func startsAddress(before string) bool {
	if before == "" {
		return true
	}
	if strings.HasSuffix(before, "](") {
		return false
	}
	r, _ := utf8.DecodeLastRuneInString(before)
	return unicode.IsSpace(r) || strings.ContainsRune("([\"'*_~|:,;", r)
}

// endsAddress tells whether an address ends where rest starts. It does when
// only punctuation separates it from the next space: "…/123)." ends there,
// "…/123?x=1" and "…/123/threads/4" are other addresses and are left alone.
func endsAddress(rest string) bool {
	for _, r := range rest {
		switch {
		case unicode.IsSpace(r) || r == '<':
			return true
		case unicode.IsLetter(r) || unicode.IsDigit(r) || strings.ContainsRune("/#=&%+-@$", r):
			return false
		}
	}
	return true
}

// astDiscordLink stands where a Discord address was in a text, once the
// room or the event it points to has been found.
type astDiscordLink struct {
	ast.BaseInline
	address string // the matrix.to address
	label   string
}

var _ ast.Node = (*astDiscordLink)(nil)
var astKindDiscordLink = ast.NewNodeKind("DiscordLink")

func (n *astDiscordLink) Dump(source []byte, level int) {
	ast.DumpHelper(n, source, level, nil, nil)
}

func (n *astDiscordLink) Kind() ast.NodeKind {
	return astKindDiscordLink
}

// discordLinkTransformer replaces the Discord addresses of a parsed message.
//
// It works on the finished text nodes, after the parser. An inline parser
// would have to be called at spaces and punctuation, and goldmark cuts its
// text nodes wherever a parser is registered: text without any link in it
// would then render differently (an HTML entity cut in two is not decoded).
// Here the parser runs as upstream set it up, and a text node is only
// touched once an address in it has been looked up and found.
type discordLinkTransformer struct{}

func (discordLinkTransformer) Transform(doc *ast.Document, reader text.Reader, pc parser.Context) {
	lc := cosmosLinks
	if lc == nil {
		return
	}
	defer lc.recovered(func() {})
	source := reader.Source()
	if !bytes.Contains(source, []byte("/channels/")) {
		return
	}
	var texts []*ast.Text
	_ = ast.Walk(doc, func(n ast.Node, entering bool) (ast.WalkStatus, error) {
		if !entering {
			return ast.WalkContinue, nil
		}
		switch n.Kind() {
		case ast.KindLink, ast.KindImage, ast.KindAutoLink, ast.KindCodeSpan, ast.KindRawHTML:
			// The label of a link, an address between < and >, code
			return ast.WalkSkipChildren, nil
		case ast.KindText:
			if node, ok := n.(*ast.Text); ok && !node.IsRaw() {
				texts = append(texts, node)
			}
		}
		return ast.WalkContinue, nil
	})
	for _, node := range texts {
		lc.replaceDiscordLinks(node, source)
	}
}

// replaceDiscordLinks puts a link node in place of each address of a text
// node that points to a room or an event, and leaves the node as it is when
// there is none. The text before, between and after the addresses stays in
// text nodes of its own, over the same bytes of the message.
func (lc *linkConversion) replaceDiscordLinks(node *ast.Text, source []byte) {
	parent, segment := node.Parent(), node.Segment
	if parent == nil || segment.Padding != 0 || segment.Start < 0 || segment.Stop > len(source) || segment.Start >= segment.Stop {
		return
	}
	var pieces []ast.Node
	offset := segment.Start
	for _, match := range discordChannelLinkRegex.FindAllSubmatchIndex(source[segment.Start:segment.Stop], -1) {
		group := func(n int) string {
			if match[2*n] < 0 {
				return ""
			}
			return string(source[segment.Start+match[2*n] : segment.Start+match[2*n+1]])
		}
		start, stop := segment.Start+match[0], segment.Start+match[1]
		line := source[stop:]
		if end := bytes.IndexByte(line, '\n'); end >= 0 {
			line = line[:end]
		}
		if !startsAddress(string(source[max(0, start-utf8.UTFMax):start])) || !endsAddress(string(line)) {
			continue
		}
		address, label, ok := lc.matrixLink(group(1), group(2), group(3))
		if !ok {
			continue
		}
		if start > offset {
			pieces = append(pieces, ast.NewTextSegment(text.NewSegment(offset, start)))
		}
		pieces = append(pieces, &astDiscordLink{address: address, label: label})
		offset = stop
	}
	if len(pieces) == 0 {
		return
	}
	// What follows the last address keeps the line break of the node
	rest := ast.NewTextSegment(text.NewSegment(offset, segment.Stop))
	rest.SetSoftLineBreak(node.SoftLineBreak())
	rest.SetHardLineBreak(node.HardLineBreak())
	if offset < segment.Stop || rest.SoftLineBreak() || rest.HardLineBreak() {
		pieces = append(pieces, rest)
	}
	for _, piece := range pieces {
		parent.InsertBefore(parent, node, piece)
	}
	parent.RemoveChild(parent, node)
}

type discordLinkHTMLRenderer struct{}

func (r *discordLinkHTMLRenderer) RegisterFuncs(reg renderer.NodeRendererFuncRegisterer) {
	reg.Register(astKindDiscordLink, r.renderDiscordLink)
}

func (r *discordLinkHTMLRenderer) renderDiscordLink(w util.BufWriter, source []byte, n ast.Node, entering bool) (ast.WalkStatus, error) {
	if node, ok := n.(*astDiscordLink); ok && entering {
		_, _ = w.WriteString(linkHTML(node.address, node.label))
	}
	return ast.WalkContinue, nil
}

func init() {
	// The renderer of message texts, embed descriptions and field values
	// (formatter.go) exists by now: package variables are set before any
	// init function runs. The renderer of embed titles and field names is
	// left alone: upstream wraps a title in a link of its own.
	discordRendererWithInlineLinks.Parser().AddOptions(parser.WithASTTransformers(
		util.Prioritized(discordLinkTransformer{}, 999),
	))
	discordRendererWithInlineLinks.Renderer().AddOptions(renderer.WithNodeRenderers(
		util.Prioritized(&discordLinkHTMLRenderer{}, 600),
	))
}

// --- Matrix to Discord -----------------------------------------------------

// convertPill is the bridge's pill converter: upstream's, then the forum
// mirror for a room upstream does not know.
func (lc *linkConversion) convertPill(displayname, mxid, eventID string, ctx format.Context) string {
	converted := lc.pill(displayname, mxid, eventID, ctx)
	// Upstream gives the display name back when it has nothing better
	if converted != displayname || lc.forum == nil || !strings.HasPrefix(mxid, "!") {
		return converted
	}
	if text, ok := lc.forum.discordLink(id.RoomID(mxid), id.EventID(eventID)); ok {
		return text
	}
	return converted
}

// A matrix.to address of a room, with one of its events or not, and the
// parameters clients add to it. Only addresses with a room id are looked
// at. An alias would have to be resolved by the homeserver, on another
// server when it is not ours, while the message waits, and the bridged
// rooms have none. An address of a user is left alone as well: a pasted
// link must not ping anyone.
//
// The characters are those of room ids, event ids and server names, and no
// others: what is glued to an address (a bracket, an underscore that closes
// an italic) must stay in the message.
var matrixToLinkRegex = regexp.MustCompile(`https?://matrix\.to/#/(?:!|%21)[A-Za-z0-9._+:%-]+` +
	`(?:/(?:\$|%24)[A-Za-z0-9._+:%-]+)?` +
	`(?:\?(?:(?:via|action)=[A-Za-z0-9.:%-]*&?)*)?`)

// escapeForDiscord is upstream's escapeDiscordMarkdown for a text that goes
// to Discord, with the matrix.to addresses in it converted. Upstream's
// function writes each link it finds as it is and escapes the text between
// them; this one does the same and converts on the way. Text without such
// an address, and the label of a link (insideLink), go through upstream's
// function itself.
func escapeForDiscord(s string, insideLink bool) string {
	lc := cosmosLinks
	if lc == nil || insideLink || !strings.Contains(s, "://matrix.to/") {
		return escapeDiscordMarkdown(s)
	}
	var builder strings.Builder
	offset := 0
	for _, match := range discordLinkRegex.FindAllStringIndex(s, -1) {
		builder.WriteString(discordMarkdownEscaper.Replace(s[offset:match[0]]))
		lc.writePlainLink(&builder, s, match[0], match[1])
		offset = match[1]
	}
	builder.WriteString(discordMarkdownEscaper.Replace(s[offset:]))
	return builder.String()
}

// writePlainLink writes s[from:to], one link found by upstream's pattern,
// with the matrix.to addresses in it converted. That pattern runs up to the
// next space, through line breaks, so "one link" can hold several addresses
// and the words of the lines between them. An address becomes a channel
// mention or a message link when the bridge or the forum mirror knows the
// room. Every other character is written as it came.
func (lc *linkConversion) writePlainLink(out *strings.Builder, s string, from, to int) {
	offset := from
	for _, match := range matrixToLinkRegex.FindAllStringIndex(s[from:to], -1) {
		start := from + match[0]
		if !startsAddress(s[:start]) {
			continue
		}
		// The punctuation that ends a sentence is not part of the address
		address := strings.TrimRight(s[start:from+match[1]], ".:?&")
		if !endsAddress(s[start+len(address):]) {
			continue
		}
		replacement := lc.convertAddress(address)
		if replacement == address {
			continue
		}
		out.WriteString(s[offset:start])
		out.WriteString(replacement)
		offset = start + len(address)
	}
	out.WriteString(s[offset:to])
}

// convertAddress is the channel mention or the message link for one
// matrix.to address of a room, and the address itself when nothing knows
// the room.
func (lc *linkConversion) convertAddress(address string) (converted string) {
	// Upstream's converter reads the database
	defer lc.recovered(func() { converted = address })
	uri, err := id.ParseMatrixToURL(address)
	if err != nil || uri == nil || uri.Sigil1 != '!' || len(uri.MXID1) == 0 {
		return address
	}
	return lc.convertPill(address, uri.PrimaryIdentifier(), uri.SecondaryIdentifier(), format.NewContext())
}

// --- Forum posts -----------------------------------------------------------

// forumLinks asks the forum mirror (forum/forum.py, GET /link) where a forum
// post or one of its messages is on the other side. The mirror checks the
// bridge's appservice token, which it holds too.
//
// The messages of a channel, in both directions, wait for each lookup. What
// the mirror can cost them is therefore bounded: an answer is remembered
// for forumMemory, a lookup waits forumTimeout at most, and once the
// lookups of forumRetryAfter have waited more than forumBudget together,
// or one has failed, the mirror is left alone for forumRetryAfter. Links to
// forum posts are left as written meanwhile.
type forumLinks struct {
	address string
	token   string
	domain  string
	client  *http.Client
	budget  time.Duration
	log     zerolog.Logger

	lock       sync.Mutex
	answers    map[string]forumMemo
	quietUntil time.Time     // the mirror is not asked before
	windowEnd  time.Time     // when the time waited is counted from zero again
	waited     time.Duration // time spent in lookups since the window started
}

const (
	forumTimeout    = 2 * time.Second
	forumBudget     = 2 * time.Second
	forumRetryAfter = 30 * time.Second
	forumMemory     = 30 * time.Second
	forumMemoryMax  = 512
)

// forumMemo is an answer of the mirror, kept for forumMemory.
type forumMemo struct {
	answer *forumAnswer // nil: the mirror does not know it
	until  time.Time
}

type forumAnswer struct {
	Guild   string `json:"guild"`
	Channel string `json:"channel"`
	Message string `json:"message"`
	Room    string `json:"room"`
	Event   string `json:"event"`
	Name    string `json:"name"`
}

// ask returns nil when the mirror does not know the post or the message,
// when it does not answer in time, and while it is left alone.
func (f *forumLinks) ask(query url.Values) *forumAnswer {
	key := query.Encode()
	start := time.Now()
	f.lock.Lock()
	memo, remembered := f.answers[key]
	quiet := start.Before(f.quietUntil)
	f.lock.Unlock()
	if remembered && start.Before(memo.until) {
		return memo.answer
	}
	if quiet {
		return nil
	}
	answer, err := f.fetch(key)
	f.settle(key, answer, err, time.Since(start))
	return answer
}

// fetch is one request to the mirror. A post or a message the mirror does
// not know is no error.
func (f *forumLinks) fetch(query string) (*forumAnswer, error) {
	req, err := http.NewRequest(http.MethodGet, f.address+"/link?"+query, nil)
	if err != nil {
		return nil, err
	}
	req.Header.Set("Authorization", "Bearer "+f.token)
	resp, err := f.client.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode == http.StatusNotFound {
		return nil, nil
	}
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("the mirror answered %d", resp.StatusCode)
	}
	var answer forumAnswer
	if err = json.NewDecoder(io.LimitReader(resp.Body, 1<<16)).Decode(&answer); err != nil {
		return nil, err
	}
	return &answer, nil
}

var errForumSlow = errors.New("the lookups took too long")

// settle remembers an answer, counts the time the lookup took and starts
// the pause when the mirror failed or has cost too much time.
func (f *forumLinks) settle(key string, answer *forumAnswer, err error, took time.Duration) {
	f.lock.Lock()
	defer f.lock.Unlock()
	now := time.Now()
	if now.After(f.windowEnd) {
		f.windowEnd = now.Add(forumRetryAfter)
		f.waited = 0
	}
	f.waited += took
	if err == nil {
		if f.answers == nil || len(f.answers) >= forumMemoryMax {
			f.answers = make(map[string]forumMemo)
		}
		f.answers[key] = forumMemo{answer: answer, until: now.Add(forumMemory)}
		if f.waited <= f.budget {
			return
		}
		err = errForumSlow
	}
	f.quietUntil = now.Add(forumRetryAfter)
	f.waited = 0
	f.log.Warn().Err(err).Dur("took", took).Dur("retry_after", forumRetryAfter).
		Msg("The forum mirror is left alone for a while, links to forum posts are left as written")
}

// matrixLink is the link to a forum post, or to one of its messages. Without
// a message the mirror gives the post's opening message: clients show a link
// to a room alone as the room's id to people who have not joined it.
func (f *forumLinks) matrixLink(guildID, channelID, messageID string) (address, label string, ok bool) {
	query := url.Values{"channel": {channelID}}
	if messageID != "" {
		query.Set("message", messageID)
	}
	answer := f.ask(query)
	if answer == nil || answer.Guild != guildID || !strings.HasPrefix(answer.Room, "!") || answer.Name == "" {
		return "", "", false
	}
	room := id.RoomID(answer.Room)
	switch {
	case strings.HasPrefix(answer.Event, "$"):
		address = room.EventURI(id.EventID(answer.Event), f.domain).MatrixToURL()
	case messageID != "":
		return "", "", false
	default:
		address = room.URI(f.domain).MatrixToURL()
	}
	label = answer.Name
	// A post's first message has the post's own id
	if messageID != "" && messageID != channelID {
		label += " › message"
	}
	return address, label, true
}

// discordLink is what to write on Discord for the room of a forum post, or
// for one of its events: a channel mention, or the address of the message.
func (f *forumLinks) discordLink(roomID id.RoomID, eventID id.EventID) (string, bool) {
	query := url.Values{"room": {string(roomID)}}
	if eventID != "" {
		query.Set("event", string(eventID))
	}
	answer := f.ask(query)
	if answer == nil || !isSnowflake(answer.Channel) {
		return "", false
	}
	if eventID == "" {
		return fmt.Sprintf("<#%s>", answer.Channel), true
	}
	if !isSnowflake(answer.Guild) || !isSnowflake(answer.Message) {
		return "", false
	}
	return fmt.Sprintf("https://discord.com/channels/%s/%s/%s", answer.Guild, answer.Channel, answer.Message), true
}

// isSnowflake tells whether s can be a Discord id: digits only.
func isSnowflake(s string) bool {
	if len(s) == 0 || len(s) > 20 {
		return false
	}
	for _, c := range s {
		if c < '0' || c > '9' {
			return false
		}
	}
	return true
}
