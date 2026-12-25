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

// Tests of links.go, which is not part of upstream mautrix-discord. The
// build runs them before it compiles the bridge.

package main

import (
	"math/rand"
	"net/http"
	"net/http/httptest"
	"os"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/bwmarrin/discordgo"
	_ "github.com/mattn/go-sqlite3"
	"github.com/rs/zerolog"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"github.com/yuin/goldmark"
	"github.com/yuin/goldmark/parser"
	"go.mau.fi/util/dbutil"
	"maunium.net/go/maulogger/v2"
	"maunium.net/go/mautrix/event"
	"maunium.net/go/mautrix/format"
	"maunium.net/go/mautrix/format/mdext"
	"maunium.net/go/mautrix/id"

	"go.mau.fi/mautrix-discord/database"
)

// The made-up guild of these tests. Guild 100 has two bridged channels (201
// #general, 202 #news), one channel without a room (203), a thread of
// #general (301) and a forum (400) with one post (401) that only the forum
// mirror knows. Channel 250 belongs to another guild, 999.
const (
	generalRoom = "https://matrix.to/#/%21general:example.org?via=example.org"
	rootEvent   = "https://matrix.to/#/%21general:example.org/$root?via=example.org"
	replyEvent  = "https://matrix.to/#/%21general:example.org/$inthread?via=example.org"
	newsEvent   = "https://matrix.to/#/%21news:example.org/$news?via=example.org"
	postOpening = "https://matrix.to/#/%21post:example.org/$opening?via=example.org"
	postReply   = "https://matrix.to/#/%21post:example.org/$reply?via=example.org"
	forumRoom   = "https://matrix.to/#/%21forumindex:example.org?via=example.org"
)

func newTestDB(t *testing.T) *database.Database {
	raw, err := dbutil.NewWithDialect(":memory:", "sqlite3")
	require.NoError(t, err)
	// One connection: each connection to :memory: is a database of its own
	raw.RawDB.SetMaxOpenConns(1)
	t.Cleanup(func() { _ = raw.Close() })
	db := database.New(raw, maulogger.Create())
	require.NoError(t, db.Upgrade())

	portal := func(channel, guild, room, name string) database.PortalKey {
		p := db.Portal.New()
		p.Key = database.NewPortalKey(channel, "")
		p.Type = discordgo.ChannelTypeGuildText
		p.GuildID = guild
		p.MXID = id.RoomID(room)
		p.Name = name
		p.Insert()
		return p.Key
	}
	message := func(key database.PortalKey, discordID, part, thread, mxid string) {
		m := db.Message.New()
		m.DiscordID = discordID
		m.AttachmentID = part
		m.Channel = key
		m.SenderID = "1"
		m.Timestamp = time.Now()
		m.ThreadID = thread
		m.MXID = id.EventID(mxid)
		m.SenderMXID = "@someone:example.org"
		m.Insert()
	}
	general := portal("201", "100", "!general:example.org", "#general")
	news := portal("202", "100", "!news:example.org", "#news")
	portal("203", "100", "", "#no-room")
	portal("204", "100", "!odd:example.org", "#a<b>&c")
	portal("205", "100", "!unnamed:example.org", "")
	portal("250", "999", "!other:example.org", "#elsewhere")

	thread := db.Thread.New()
	thread.ID = "301"
	thread.ParentID = "201"
	thread.RootDiscordID = "501"
	thread.RootMXID = "$root"
	thread.Insert()

	message(general, "501", "", "", "$root")
	message(general, "502", "", "301", "$inthread")
	// A message with two attachments is two events: the link is to the first
	message(news, "503", "b2", "", "$news-second")
	message(news, "503", "a1", "", "$news")
	return db
}

// fakeForum answers like GET /link of forum/forum.py and keeps what it was
// asked, so the tests also pin the queries the bridge sends.
type fakeForum struct {
	*httptest.Server
	lock    sync.Mutex
	queries []string
	guild   string
}

func newFakeForum(t *testing.T) *fakeForum {
	forum := &fakeForum{guild: "100"}
	forum.Server = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		forum.lock.Lock()
		forum.queries = append(forum.queries, r.URL.RawQuery)
		guild := forum.guild
		forum.lock.Unlock()
		if r.URL.Path != "/link" || r.Header.Get("Authorization") != "Bearer as-token" {
			http.Error(w, `{"error": "Not allowed."}`, http.StatusUnauthorized)
			return
		}
		q := r.URL.Query()
		answer := ""
		switch {
		case q.Get("channel") == "401" && q.Get("message") == "":
			answer = `"channel": "401", "room": "!post:example.org", "name": "📌 DuckOS", "event": "$opening"`
		case q.Get("channel") == "401" && q.Get("message") == "401":
			answer = `"channel": "401", "room": "!post:example.org", "name": "📌 DuckOS", "event": "$opening"`
		case q.Get("channel") == "401" && q.Get("message") == "601":
			answer = `"channel": "401", "room": "!post:example.org", "name": "📌 DuckOS", "event": "$reply"`
		case q.Get("channel") == "400" && q.Get("message") == "":
			answer = `"channel": "400", "room": "!forumindex:example.org", "name": "#cosmos-help"`
		case q.Get("room") == "!post:example.org" && q.Get("event") == "":
			answer = `"channel": "401", "room": "!post:example.org", "name": "📌 DuckOS"`
		case q.Get("room") == "!post:example.org" && q.Get("event") == "$reply":
			answer = `"channel": "401", "room": "!post:example.org", "name": "📌 DuckOS", "message": "601"`
		case q.Get("room") == "!forumindex:example.org" && q.Get("event") == "":
			answer = `"channel": "400", "room": "!forumindex:example.org", "name": "#cosmos-help"`
		default:
			http.Error(w, `{"error": "Not a mirrored post."}`, http.StatusNotFound)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"guild": "` + guild + `", ` + answer + `}`))
	}))
	t.Cleanup(forum.Close)
	return forum
}

func (forum *fakeForum) asked() []string {
	forum.lock.Lock()
	defer forum.lock.Unlock()
	asked := forum.queries
	forum.queries = nil
	return asked
}

// upstreamPill stands in for upstream's pill converter, which needs a
// running bridge: it knows #general, by id and by alias, and message 501.
func upstreamPill(displayname, mxid, eventID string, _ format.Context) string {
	if mxid != "!general:example.org" && mxid != "#general:example.org" {
		return displayname
	}
	switch eventID {
	case "":
		return "<#201>"
	case "$root":
		return "https://discord.com/channels/100/201/501"
	}
	return displayname
}

// newTestLinks turns the conversion on for one test, with the made-up guild.
func newTestLinks(t *testing.T) (*linkConversion, *fakeForum) {
	forum := newFakeForum(t)
	lc := &linkConversion{
		db:     newTestDB(t),
		domain: "example.org",
		pill:   upstreamPill,
		log:    zerolog.Nop(),
		forum: &forumLinks{
			address: forum.URL,
			token:   "as-token",
			domain:  "example.org",
			client:  &http.Client{Timeout: 2 * time.Second},
			budget:  forumBudget,
			log:     zerolog.Nop(),
		},
	}
	previous, previousPill := cosmosLinks, matrixHTMLParser.PillConverter
	cosmosLinks = lc
	matrixHTMLParser.PillConverter = lc.convertPill
	t.Cleanup(func() {
		cosmosLinks = previous
		matrixHTMLParser.PillConverter = previousPill
	})
	return lc, forum
}

// forgetForum makes the mirror be asked again: no answer remembered, no
// pause, no time counted.
func forgetForum(lc *linkConversion) {
	f := lc.forum
	f.lock.Lock()
	defer f.lock.Unlock()
	f.answers, f.quietUntil, f.windowEnd, f.waited = nil, time.Time{}, time.Time{}, 0
}

func forumPaused(lc *linkConversion) bool {
	lc.forum.lock.Lock()
	defer lc.forum.lock.Unlock()
	return time.Now().Before(lc.forum.quietUntil)
}

func TestMatrixLink(t *testing.T) {
	lc, forum := newTestLinks(t)
	tests := []struct {
		name                    string
		guild, channel, message string
		address, label          string
	}{
		{"Channel", "100", "201", "", generalRoom, "#general"},
		{"Message", "100", "201", "501", rootEvent, "#general › message"},
		{"Message with two attachments", "100", "202", "503", newsEvent, "#news › message"},
		{"Message the bridge never carried", "100", "201", "777", "", ""},
		{"Thread", "100", "301", "", rootEvent, "#general › thread"},
		{"Message of a thread", "100", "301", "502", replyEvent, "#general › message"},
		{"Channel without a room", "100", "203", "", "", ""},
		{"Channel without a name", "100", "205", "", "", ""},
		{"Channel of another guild", "100", "250", "", "", ""},
		{"Unknown channel", "100", "999", "", "", ""},
		{"Not an id", "100", "201", "abc", "", ""},
		{"Forum post", "100", "401", "", postOpening, "📌 DuckOS"},
		{"Opening message of a forum post", "100", "401", "401", postOpening, "📌 DuckOS"},
		{"Message of a forum post", "100", "401", "601", postReply, "📌 DuckOS › message"},
		{"Unknown message of a forum post", "100", "401", "777", "", ""},
		{"Forum channel", "100", "400", "", forumRoom, "#cosmos-help"},
		{"Forum post under another guild's id", "999", "401", "", "", ""},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			address, label, ok := lc.matrixLink(test.guild, test.channel, test.message)
			assert.Equal(t, test.address, address)
			assert.Equal(t, test.label, label)
			assert.Equal(t, test.address != "", ok)
		})
	}

	t.Run("The forum mirror is asked for what the bridge does not know only", func(t *testing.T) {
		forgetForum(lc)
		forum.asked()
		lc.matrixLink("100", "201", "501")
		lc.matrixLink("100", "301", "")
		lc.matrixLink("100", "201", "777")
		assert.Empty(t, forum.asked())
		lc.matrixLink("100", "401", "")
		lc.matrixLink("100", "401", "601")
		assert.Equal(t, []string{"channel=401", "channel=401&message=601"}, forum.asked())
		// An answer is remembered: the same link again costs no request
		for range 5 {
			address, _, ok := lc.matrixLink("100", "401", "601")
			assert.True(t, ok)
			assert.Equal(t, postReply, address)
			_, _, ok = lc.matrixLink("100", "401", "777")
			assert.False(t, ok)
		}
		assert.Equal(t, []string{"channel=401&message=777"}, forum.asked())
	})
	t.Run("Wrong token", func(t *testing.T) {
		forgetForum(lc)
		lc.forum.token = "another"
		defer func() {
			lc.forum.token = "as-token"
			forgetForum(lc)
		}()
		_, _, ok := lc.matrixLink("100", "401", "")
		assert.False(t, ok)
		assert.True(t, forumPaused(lc))
	})
	t.Run("Forum mirror down", func(t *testing.T) {
		forgetForum(lc)
		forum.Close()
		_, _, ok := lc.matrixLink("100", "401", "")
		assert.False(t, ok)
		address, _, ok := lc.matrixLink("100", "201", "")
		assert.True(t, ok)
		assert.Equal(t, generalRoom, address)
	})
	t.Run("No forum mirror", func(t *testing.T) {
		lc.forum = nil
		_, _, ok := lc.matrixLink("100", "401", "")
		assert.False(t, ok)
	})
	t.Run("Database closed", func(t *testing.T) {
		require.NoError(t, lc.db.Close())
		_, _, ok := lc.matrixLink("100", "201", "")
		assert.False(t, ok)
	})
}

func TestEndsAddress(t *testing.T) {
	for rest, expected := range map[string]bool{
		"":             true,
		" and more":    true,
		"\nnext line":  true,
		").":           true,
		"?":            true,
		"**":           true,
		"<@123>":       true,
		"?x=1":         false,
		"/threads/4":   false,
		"/":            false,
		"#anchor":      false,
		".png":         false,
		"é":            false,
		"\u00a0spaced": true,
	} {
		assert.Equal(t, expected, endsAddress(rest), "%q", rest)
	}
}

func TestStartsAddress(t *testing.T) {
	for before, expected := range map[string]bool{
		"":                true,
		"see ":            true,
		"line\n":          true,
		"tab\t":           true,
		"nbsp\u00a0":      true,
		"(":               true,
		"[":               true,
		`"`:               true,
		"**":              true,
		"__":              true,
		"~~":              true,
		"||":              true,
		"link:":           true,
		"one,":            true,
		"x":               false,
		"é":               false,
		"1":               false,
		"example.com/":    false,
		"?to=":            false,
		"a&":              false,
		`\`:               false,
		"<":               false,
		"[label](":        false,
		"zero\u200b":      false,
		"broken\xff":      false,
		"emoji\U0001F600": false,
	} {
		assert.Equal(t, expected, startsAddress(before), "%q", before)
	}
}

// Upstream's renderers as formatter.go builds them, without what links.go
// adds to one of them in its init function.
var pristineRenderer = goldmark.New(
	goldmark.WithParser(mdext.ParserWithoutFeatures(removeFeaturesAndLinks...)),
	fixIndentedParagraphs, format.HTMLOptions, discordExtensions,
)
var pristineRendererWithInlineLinks = goldmark.New(
	goldmark.WithParser(mdext.ParserWithoutFeatures(removeFeaturesExceptLinks...)),
	fixIndentedParagraphs, format.HTMLOptions, discordExtensions,
)

// renderPristine is renderDiscordMarkdownOnlyHTML of formatter.go on those.
func renderPristine(portal *Portal, text string, allowInlineLinks bool) string {
	text = escapeFixer.ReplaceAllStringFunc(text, escapeReplacement)
	var buf strings.Builder
	ctx := parser.NewContext()
	ctx.Set(parserContextPortal, portal)
	renderer := pristineRenderer
	if allowInlineLinks {
		renderer = pristineRendererWithInlineLinks
	}
	if err := renderer.Convert([]byte(text), &buf, parser.WithContext(ctx)); err != nil {
		panic(err)
	}
	return format.UnwrapSingleParagraph(buf.String())
}

func TestRenderDiscordLinks(t *testing.T) {
	lc, _ := newTestLinks(t)
	portal := &Portal{
		Portal: &database.Portal{GuildID: "100"},
		bridge: &DiscordBridge{DB: lc.db},
	}
	general := `<a href="` + generalRoom + `">#general</a>`
	news := `<a href="` + newsEvent + `">#news › message</a>`
	tests := []struct {
		name     string
		input    string
		expected string
	}{
		{"Message link", "look at what santa brought https://discord.com/channels/100/202/503",
			"look at what santa brought " + news},
		{"Channel link", "https://discord.com/channels/100/201", general},
		{"Link in a sentence", "(see https://discord.com/channels/100/201).", "(see " + general + ")."},
		{"Link before a question mark", "seen https://discord.com/channels/100/201?", "seen " + general + "?"},
		{"Two links", "https://discord.com/channels/100/201 https://discord.com/channels/100/202/503",
			general + " " + news},
		{"Link on a second line", "first\nhttps://discord.com/channels/100/201", "first<br>\n" + general},
		{"Link before a second line", "https://discord.com/channels/100/201\nsecond", general + "<br>\nsecond"},
		{"Link before a hard break", "https://discord.com/channels/100/201\\\nsecond", general + "<br>\nsecond"},
		{"Link after a tab", "a\thttps://discord.com/channels/100/201", "a\t" + general},
		{"Link after a quote mark", `"https://discord.com/channels/100/201"`, "&quot;" + general + "&quot;"},
		{"Link in a quote", "> https://discord.com/channels/100/201", "<blockquote>\n<p>" + general + "</p>\n</blockquote>"},
		{"Entities around a link", "Q&amp;A: https://discord.com/channels/100/201 &lt;3", "Q&amp;A: " + general + " &lt;3"},
		{"Bold link", "**https://discord.com/channels/100/201**", "<strong>" + general + "</strong>"},
		{"Canary", "https://canary.discord.com/channels/100/201", general},
		{"PTB", "https://ptb.discord.com/channels/100/201", general},
		{"discordapp.com", "https://discordapp.com/channels/100/201", general},
		{"Thread link", "https://discord.com/channels/100/301",
			`<a href="` + rootEvent + `">#general › thread</a>`},
		{"Forum post link", "https://discord.com/channels/100/401",
			`<a href="` + postOpening + `">📌 DuckOS</a>`},
		{"Message of a forum post", "https://discord.com/channels/100/401/601",
			`<a href="` + postReply + `">📌 DuckOS › message</a>`},
		{"Label is escaped", "https://discord.com/channels/100/204",
			`<a href="https://matrix.to/#/%21odd:example.org?via=example.org">#a&lt;b&gt;&amp;c</a>`},

		{"Unknown channel", "https://discord.com/channels/100/999", "https://discord.com/channels/100/999"},
		{"Message the bridge never carried", "https://discord.com/channels/100/201/777",
			"https://discord.com/channels/100/201/777"},
		{"Longer address", "https://discord.com/channels/100/201?x=1", "https://discord.com/channels/100/201?x=1"},
		{"Longer path", "https://discord.com/channels/100/201/501/9", "https://discord.com/channels/100/201/501/9"},
		{"Direct message", "https://discord.com/channels/@me/201", "https://discord.com/channels/@me/201"},
		{"Another site", "https://example.com/channels/100/201", "https://example.com/channels/100/201"},
		{"Inside a word", "xhttps://discord.com/channels/100/201", "xhttps://discord.com/channels/100/201"},
		{"Inside another address", "https://example.com/?to=https://discord.com/channels/100/201",
			"https://example.com/?to=https://discord.com/channels/100/201"},
		{"After a backslash", `\https://discord.com/channels/100/201`, `\https://discord.com/channels/100/201`},
		{"Inline code", "`https://discord.com/channels/100/201`", "<code>https://discord.com/channels/100/201</code>"},
		{"Code block", "```\nhttps://discord.com/channels/100/201\n```",
			"<pre><code>https://discord.com/channels/100/201\n</code></pre>"},
		{"Label of a link", "[https://discord.com/channels/100/201](https://example.com)",
			`<a href="https://example.com">https://discord.com/channels/100/201</a>`},

		{"Mention of a thread", "see <#301>", `see <a href="` + rootEvent + `">#general › thread</a>`},
		{"Mention of a forum post", "<#401>", `<a href="` + postOpening + `">📌 DuckOS</a>`},
		{"Mention of a forum", "ask in <#400>", `ask in <a href="` + forumRoom + `">#cosmos-help</a>`},
		{"Mention of an unknown channel", "<#999>", "<#999>"},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			assert.Equal(t, test.expected, portal.renderDiscordMarkdownOnlyHTML(test.input, true))
		})
	}

	t.Run("Left to upstream", func(t *testing.T) {
		on := map[string]string{}
		inputs := []string{
			"<https://discord.com/channels/100/201>",
			"[text](https://discord.com/channels/100/201)",
			"[text](<https://discord.com/channels/100/201>)",
			"![text](https://discord.com/channels/100/201)",
		}
		for _, input := range inputs {
			on[input] = portal.renderDiscordMarkdownOnlyHTML(input, true)
		}
		cosmosLinks = nil
		defer func() { cosmosLinks = lc }()
		for _, input := range inputs {
			assert.Equal(t, portal.renderDiscordMarkdownOnlyHTML(input, true), on[input], "%q", input)
			assert.NotContains(t, on[input], "matrix.to", "%q", input)
		}
	})
	t.Run("Titles and field names of embeds are left alone", func(t *testing.T) {
		// Upstream wraps a title in a link of its own. A mention in one is
		// converted as upstream converts the mention of a channel.
		for _, input := range []string{
			"https://discord.com/channels/100/201",
			"see https://discord.com/channels/100/202/503 now",
		} {
			assert.Equal(t, input, portal.renderDiscordMarkdownOnlyHTML(input, false))
		}
	})
	t.Run("Nothing changes while the conversion is off", func(t *testing.T) {
		cosmosLinks = nil
		defer func() { cosmosLinks = lc }()
		for input, expected := range map[string]string{
			"look at what santa brought https://discord.com/channels/100/202/503": "look at what santa brought https://discord.com/channels/100/202/503",
			"**https://discord.com/channels/100/201**":                            "<strong>https://discord.com/channels/100/201</strong>",
			"see <#301>": "see <#301>",
			"<#401>":     "<#401>",
		} {
			assert.Equal(t, expected, portal.renderDiscordMarkdownOnlyHTML(input, true), "%q", input)
		}
	})
}

// plainLinks is what a text without formatting becomes on its way to
// Discord.
func plainLinks(text string) string {
	return escapeForDiscord(text, false)
}

func TestConvertPlainLinks(t *testing.T) {
	lc, forum := newTestLinks(t)
	general := "https://matrix.to/#/!general:example.org?via=example.org"
	tests := []struct {
		name     string
		input    string
		expected string
	}{
		{"Room", general, "<#201>"},
		{"Room without via", "https://matrix.to/#/!general:example.org", "<#201>"},
		{"Room, escaped", "https://matrix.to/#/%21general%3Aexample.org", "<#201>"},
		{"Room, http", "http://matrix.to/#/!general:example.org", "<#201>"},
		{"Event", "https://matrix.to/#/!general:example.org/$root?via=example.org&via=matrix.org",
			"https://discord.com/channels/100/201/501"},
		{"Event the bridge never carried", "https://matrix.to/#/!general:example.org/$other?via=example.org",
			"https://matrix.to/#/!general:example.org/$other?via=example.org"},
		{"Room of a forum post", "https://matrix.to/#/!post:example.org?via=example.org", "<#401>"},
		{"Event of a forum post", "https://matrix.to/#/!post:example.org/$reply?via=example.org",
			"https://discord.com/channels/100/401/601"},
		{"Unknown event of a forum post", "https://matrix.to/#/!post:example.org/$other?via=example.org",
			"https://matrix.to/#/!post:example.org/$other?via=example.org"},
		{"Room of a forum", "https://matrix.to/#/!forumindex:example.org?via=example.org", "<#400>"},
		{"Unknown room", "https://matrix.to/#/!nowhere:example.org", "https://matrix.to/#/!nowhere:example.org"},
		{"Room alias", "https://matrix.to/#/#general:example.org", "https://matrix.to/#/#general:example.org"},
		{"User", "https://matrix.to/#/@someone:example.org", "https://matrix.to/#/@someone:example.org"},
		{"Another site", "https://example.com/#/!general:example.org", "https://example.com/#/!general:example.org"},
		{"Not a room", "https://matrix.to/", "https://matrix.to/"},
		{"Inside another address", "https://example.com/?to=" + general, "https://example.com/?to=" + general},
		{"Inside an address of another kind", "ftp://x/?u=" + general, "ftp://x/?u=" + general},
		{"Inside an address without a scheme", "example.com/r?to=" + general, "example.com/r?to=" + general},
		{"Inside a word", "x" + general, "x" + general},
		{"Destination of a markdown link", "[label](" + general + ")", "[label](" + general + ")"},
		{"In brackets", "[" + general + "]", "[<#201>]"},
		{"In quote marks", `"` + general + `"`, `"<#201>"`},
		{"Another parameter", general + "&x=1", general + "&x=1"},
		{"A longer path", "https://matrix.to/#/!general:example.org/$root/more", "https://matrix.to/#/!general:example.org/$root/more"},
		{"Two addresses", general + "\nhttps://matrix.to/#/!post:example.org", "<#201>\n<#401>"},
		{"Closing bracket", general + "]\nnext", "<#201>]\nnext"},
		{"Closing italic", general + "_\nnext", "<#201>_\nnext"},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			assert.Equal(t, test.expected, plainLinks(test.input))
		})
	}

	t.Run("What the forum mirror is asked", func(t *testing.T) {
		forgetForum(lc)
		forum.asked()
		plainLinks(general)
		plainLinks("https://matrix.to/#/!general:example.org/$root")
		plainLinks("https://matrix.to/#/@someone:example.org")
		plainLinks("https://matrix.to/#/#general:example.org")
		assert.Empty(t, forum.asked())
		plainLinks("https://matrix.to/#/!post:example.org")
		plainLinks("https://matrix.to/#/!post:example.org/$reply")
		assert.Equal(t, []string{"room=%21post%3Aexample.org", "event=%24reply&room=%21post%3Aexample.org"}, forum.asked())
	})
	t.Run("In a text", func(t *testing.T) {
		assert.Equal(t, `see <#201>, ok\_then`, escapeForDiscord("see "+general+", ok_then", false))
	})
	t.Run("The label of a link is left to upstream", func(t *testing.T) {
		assert.Equal(t, general, escapeForDiscord(general, true))
	})
	t.Run("Same as upstream when nothing is converted", func(t *testing.T) {
		for _, input := range []string{
			"hello_world https://matrix.to/#/!nowhere:example.org *testing* https://a_b_c/*def*",
			"https://matrix.to/#/@someone:example.org\n_next_ line",
			"a<b https://matrix.to/#/#general:example.org|c",
			`\_*~| https://matrix.to/`,
			"https://matrix.to/#/!nowhere:example.org\ufefffoo_bar",
		} {
			assert.Equal(t, escapeDiscordMarkdown(input), escapeForDiscord(input, false), "%q", input)
		}
	})
	t.Run("Off", func(t *testing.T) {
		cosmosLinks = nil
		defer func() { cosmosLinks = lc }()
		assert.Equal(t, "see "+general, escapeForDiscord("see "+general, false))
	})
	t.Run("Upstream's lookup panics", func(t *testing.T) {
		lc.pill = func(string, string, string, format.Context) string { panic("the database is gone") }
		defer func() { lc.pill = upstreamPill }()
		assert.Equal(t, "see "+general+"\nthanks", escapeForDiscord("see "+general+"\nthanks", false))
		assert.Equal(t, "https://matrix.to/#/!post:example.org", plainLinks("https://matrix.to/#/!post:example.org"))
	})
}

func TestMatrixMessagesToDiscord(t *testing.T) {
	newTestLinks(t)
	portal := &Portal{}
	plain := func(body string) string {
		text, _ := portal.parseMatrixHTML(&event.MessageEventContent{MsgType: event.MsgText, Body: body}, nil)
		return text
	}
	formatted := func(html string) string {
		text, _ := portal.parseMatrixHTML(&event.MessageEventContent{
			MsgType: event.MsgText, Body: "unused", Format: event.FormatHTML, FormattedBody: html,
		}, nil)
		return text
	}
	assert.Equal(t, "the last article in <#201>",
		plain("the last article in https://matrix.to/#/!general:example.org?via=example.org"))
	assert.Equal(t, "https://discord.com/channels/100/401/601",
		plain("https://matrix.to/#/!post:example.org/$reply?via=example.org"))
	assert.Equal(t, "nothing here: https://matrix.to/#/!nowhere:example.org",
		plain("nothing here: https://matrix.to/#/!nowhere:example.org"))

	// A room chosen with # in a client: a pill whose label is the room's id
	assert.Equal(t, "the last article in <#201>", formatted(
		`the last article in <a href="https://matrix.to/#/!general:example.org?via=example.org">!general:example.org</a>`))
	assert.Equal(t, "look at <#401>", formatted(
		`look at <a href="https://matrix.to/#/!post:example.org?via=example.org">!post:example.org</a>`))
	assert.Equal(t, "https://discord.com/channels/100/401/601", formatted(
		`<a href="https://matrix.to/#/!post:example.org/$reply?via=example.org">a message</a>`))
	// An alias in a pill is resolved by upstream, as before
	assert.Equal(t, "<#201>", formatted(
		`<a href="https://matrix.to/#/#general:example.org">#general:example.org</a>`))
	// A pasted address that the client sent as a link to itself
	assert.Equal(t, "<#401>", formatted(
		`<a href="https://matrix.to/#/!post:example.org?via=example.org">https://matrix.to/#/!post:example.org?via=example.org</a>`))
	// A pasted address inside formatted text, and the line after it
	assert.Equal(t, "**look** <#401>\nthanks", formatted(
		`<strong>look</strong> https://matrix.to/#/!post:example.org?via=example.org<br>thanks`))
	// An address as the label of a link to somewhere else stays a label
	assert.Equal(t, "[https://matrix.to/#/!general:example.org](https://example.com)", formatted(
		`<a href="https://example.com">https://matrix.to/#/!general:example.org</a>`))
	// Code is left alone
	assert.Equal(t, "`https://matrix.to/#/!post:example.org`", formatted(
		`<code>https://matrix.to/#/!post:example.org</code>`))
}

// What follows an address in a plain text must reach Discord: upstream's
// link pattern runs through line breaks, so "the link" it finds can hold
// the next line as well.
func TestTextAroundPlainLinksIsKept(t *testing.T) {
	newTestLinks(t)
	portal := &Portal{}
	plain := func(body string) string {
		text, _ := portal.parseMatrixHTML(&event.MessageEventContent{MsgType: event.MsgText, Body: body}, nil)
		return text
	}
	general := "https://matrix.to/#/!general:example.org?via=example.org"
	post := "https://matrix.to/#/!post:example.org?via=example.org"
	for input, expected := range map[string]string{
		"see " + general + "\nthanks all":                  "see <#201>\nthanks all",
		general + "\n" + post:                              "<#201>\n<#401>",
		general + "\n" + post + "\nand you":                "<#201>\n<#401>\nand you",
		"(" + general + ")more":                            "(" + general + ")more",
		"(" + general + ")":                                "(<#201>)",
		"is it " + general + "?":                           "is it <#201>?",
		general + ".\nnext":                                "<#201>.\nnext",
		general + "\tthen a tab":                           "<#201>\tthen a tab",
		general + "&x=1":                                   general + "&x=1",
		general + "/more":                                  general + "/more",
		"https://matrix.to/#/!general:example.org\nno via": "<#201>\nno via",
		"**" + general + "**":                              `\*\*<#201>**`,
	} {
		assert.Equal(t, expected, plain(input), "%q", input)
	}
}

// Thousands of made-up texts: whatever is around them, the output is
// upstream's own with addresses replaced, and nothing else. Putting the
// addresses back must give upstream's output for the same text.
func TestOnlyAddressesAreReplaced(t *testing.T) {
	newTestLinks(t)
	conversions := [][2]string{
		{"https://matrix.to/#/!general:example.org/$root?via=example.org", "https://discord.com/channels/100/201/501"},
		{"https://matrix.to/#/!post:example.org/$reply?via=example.org", "https://discord.com/channels/100/401/601"},
		{"https://matrix.to/#/!general:example.org?via=example.org", "<#201>"},
		{"https://matrix.to/#/!post:example.org?via=example.org", "<#401>"},
		{"https://matrix.to/#/!forumindex:example.org", "<#400>"},
	}
	others := []string{
		"https://matrix.to/#/!nowhere:example.org?via=example.org",
		"https://matrix.to/#/!general:example.org/$other?via=example.org",
		"https://matrix.to/#/@someone:example.org",
		"https://matrix.to/#/#general:example.org",
		"https://example.com/a_b",
		"hello", "a<b", "#tag", "é", "1",
	}
	// What can be glued behind an address without being part of it. A
	// letter, a digit, a dot followed by one, "-" and "%" would be read as
	// the end of the server name: that is the address as written.
	marks := []string{"(", ")", ",", "?", "!", ";", `"`, "'", "]", "|", `\`, "**b**", "_x_", "~~s~~", "`code`",
		".\n", ". ", ":\n", "?\n", "&\n"}
	separators := []string{" ", " ", "\n", "\t", "\r\n", "\u00a0", ""}

	random := rand.New(rand.NewSource(1))
	pick := func(from []string) string { return from[random.Intn(len(from))] }
	converted := 0
	for range 20000 {
		var text strings.Builder
		afterAddress := false
		for range 1 + random.Intn(8) {
			separator := pick(separators)
			text.WriteString(separator)
			switch kind := random.Intn(3); {
			case kind == 0 || (afterAddress && separator == ""):
				text.WriteString(pick(marks))
				afterAddress = false
			case kind == 1:
				text.WriteString(conversions[random.Intn(len(conversions))][0])
				afterAddress = true
			default:
				text.WriteString(pick(others))
				afterAddress = false
			}
		}
		input := text.String()
		output := escapeForDiscord(input, false)
		restored := output
		for _, conversion := range conversions {
			restored = strings.ReplaceAll(restored, conversion[1], conversion[0])
		}
		if restored != output {
			converted++
		}
		if !assert.Equal(t, escapeDiscordMarkdown(input), restored, "%q gave %q", input, output) {
			return
		}
	}
	// The texts must exercise the conversion, not only its absence
	assert.Greater(t, converted, 5000)
}

func TestForumMirrorIsLeftAloneAfterAFailure(t *testing.T) {
	lc, _ := newTestLinks(t)
	var requests atomic.Int32
	release := make(chan struct{})
	hanging := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests.Add(1)
		select {
		case <-release:
		case <-r.Context().Done():
		}
	}))
	defer hanging.Close()
	defer close(release)
	lc.forum.address = hanging.URL
	lc.forum.client = &http.Client{Timeout: 100 * time.Millisecond}

	start := time.Now()
	for range 20 {
		_, _, ok := lc.matrixLink("100", "401", "")
		assert.False(t, ok)
		assert.Equal(t, "https://matrix.to/#/!post:example.org", plainLinks("https://matrix.to/#/!post:example.org"))
	}
	assert.Equal(t, int32(1), requests.Load(), "one lookup waits for the mirror, the others do not ask")
	assert.Less(t, time.Since(start), 2*time.Second)
	// What the bridge knows itself is converted meanwhile
	address, _, ok := lc.matrixLink("100", "201", "")
	assert.True(t, ok)
	assert.Equal(t, generalRoom, address)
	assert.Equal(t, "<#201>", plainLinks("https://matrix.to/#/!general:example.org"))
	// And the mirror is asked again once the pause is over
	forgetForum(lc)
	lc.matrixLink("100", "401", "")
	assert.Equal(t, int32(2), requests.Load())
}

// A mirror that answers, but slowly, fails no lookup. The time its answers
// take is counted, and it is left alone once they have cost too much.
func TestForumMirrorThatAnswersSlowly(t *testing.T) {
	lc, _ := newTestLinks(t)
	portal := &Portal{Portal: &database.Portal{GuildID: "100"}, bridge: &DiscordBridge{DB: lc.db}}
	var requests atomic.Int32
	slow := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests.Add(1)
		time.Sleep(100 * time.Millisecond)
		http.Error(w, `{"error": "Not a mirrored forum or post."}`, http.StatusNotFound)
	}))
	defer slow.Close()
	lc.forum.address = slow.URL
	lc.forum.client = &http.Client{Timeout: time.Second}
	lc.forum.budget = 250 * time.Millisecond

	// The same unknown room twenty times is one lookup
	body := strings.TrimSpace(strings.Repeat("https://matrix.to/#/!elsewhere:matrix.org ", 20))
	assert.Equal(t, body, plainLinks(body))
	assert.Equal(t, int32(1), requests.Load())
	assert.False(t, forumPaused(lc))

	// Many unknown channels in one message: three lookups pass the budget
	var message strings.Builder
	for n := range 40 {
		message.WriteString("<#" + strconv.Itoa(7000+n) + "> ")
	}
	forgetForum(lc)
	requests.Store(0)
	start := time.Now()
	rendered := portal.renderDiscordMarkdownOnlyHTML(message.String(), true)
	assert.Equal(t, int32(3), requests.Load())
	assert.Less(t, time.Since(start), time.Second)
	assert.True(t, forumPaused(lc))
	assert.Equal(t, 40, strings.Count(rendered, "<#70"), "every mention is still there, as upstream writes it")
	// The other direction does not ask either while the mirror is left alone
	assert.Equal(t, "https://matrix.to/#/!post:example.org", plainLinks("https://matrix.to/#/!post:example.org"))
	assert.Equal(t, int32(3), requests.Load())
	assert.Equal(t, "<#201>", plainLinks("https://matrix.to/#/!general:example.org"))
}

// Text without a link that resolves must render exactly as upstream renders
// it, with the conversion on or off: the first version of links.go found
// addresses with an inline parser, and goldmark then cut its text where that
// parser could start, which left HTML entities undecoded.
func TestDiscordTextIsUpstreams(t *testing.T) {
	lc, _ := newTestLinks(t)
	portal := &Portal{Portal: &database.Portal{GuildID: "100"}, bridge: &DiscordBridge{DB: lc.db}}
	// Each address with the link it becomes. One address per target, so
	// that putting the addresses back is a plain replacement.
	conversions := [][2]string{
		{"https://discord.com/channels/100/201", `<a href="` + generalRoom + `">#general</a>`},
		{"https://discord.com/channels/100/201/501", `<a href="` + rootEvent + `">#general › message</a>`},
		{"https://discord.com/channels/100/202/503", `<a href="` + newsEvent + `">#news › message</a>`},
		{"https://discord.com/channels/100/301", `<a href="` + rootEvent + `">#general › thread</a>`},
		{"https://discord.com/channels/100/401/601", `<a href="` + postReply + `">📌 DuckOS › message</a>`},
		{"https://discord.com/channels/100/400", `<a href="` + forumRoom + `">#cosmos-help</a>`},
	}
	others := []string{
		"https://discord.com/channels/100/999", "https://discord.com/channels/100/201/777", "https://discord.com/channels/999/201",
		"https://discord.com/channels/@me/201", "https://discord.com/channels/100/201?x=1", "https://discord.com/channels/100/201/501/9",
		"https://example.com/a_b", "<#999>", "<@&5>", "<t:1700000000>", "@everyone",
		"[x](https://example.com)", "[x](https://discord.com/channels/100/201)", "<https://discord.com/channels/100/201>",
		"hello", "world", "é", "日本", "x_y", "1", "*", "**", "__", "~~", "||", "`", "```", "\n```\n", "> ", "# ", "- ", "(", ")", "[", "]", "](",
		`\`, `\*`, `\_`, `\ `, `\\`, `\(`, `\:`, `\;`, `\"`,
		"&amp;", "&lt;", "&gt;", "&quot;", "&#39;", "&nbsp;", "&", ";", ":", ",", "'", `"`, ".", "!", "?", "-", "_", "<", ">", "|", "~", "/", "=", "#", "@",
		"<b>", "http://", "https://",
	}
	glue := []string{" ", " ", " ", "", "", "  ", "    ", "\n", "\n", "\n\n", "\t", "\r\n", "\u00a0", " \n", "  \n", "    \n", "\\\n"}

	render := func(text string, inline, on bool) string {
		if !on {
			cosmosLinks = nil
			defer func() { cosmosLinks = lc }()
		}
		return portal.renderDiscordMarkdownOnlyHTML(text, inline)
	}
	random := rand.New(rand.NewSource(2))
	pick := func(from []string) string { return from[random.Intn(len(from))] }
	converted := 0
	for n := range 30000 {
		var text strings.Builder
		for range 1 + random.Intn(8) {
			text.WriteString(pick(glue))
			if random.Intn(3) == 0 {
				text.WriteString(conversions[random.Intn(len(conversions))][0])
			} else {
				text.WriteString(pick(others))
			}
		}
		input, inline := text.String(), n%4 != 0
		// The mentions of a channel are upstream's code in both renderers
		upstream := renderPristine(portal, input, inline)
		if !assert.Equal(t, upstream, render(input, inline, false), "conversion off: %q", input) {
			return
		}
		on := render(input, inline, true)
		restored := on
		for _, conversion := range conversions {
			restored = strings.ReplaceAll(restored, conversion[1], conversion[0])
		}
		if restored != on {
			converted++
		}
		if !assert.Equal(t, upstream, restored, "conversion on: %q gave %q", input, on) {
			return
		}
	}
	// The texts must exercise the conversion, not only its absence
	assert.Greater(t, converted, 5000)
	assert.False(t, forumPaused(lc), "the mirror answered throughout")
}

// TestForumMirrorContract asks the real forum mirror instead of the fake
// one: forum-link-test.py --serve loads forum/forum.py with the same
// made-up guild and prints the address to put in COSMOS_FORUM_TEST_URL.
// Skipped in the image build, where there is no mirror to ask.
func TestForumMirrorContract(t *testing.T) {
	address := os.Getenv("COSMOS_FORUM_TEST_URL")
	if address == "" {
		t.Skip("COSMOS_FORUM_TEST_URL is not set")
	}
	lc, _ := newTestLinks(t)
	lc.forum.address = address

	for _, test := range []struct {
		guild, channel, message string
		address, label          string
	}{
		{"100", "401", "", postOpening, "📌 DuckOS"},
		{"100", "401", "401", postOpening, "📌 DuckOS"},
		{"100", "401", "601", postReply, "📌 DuckOS › message"},
		{"100", "401", "777", "", ""},
		{"100", "402", "", "https://matrix.to/#/%21bare:example.org?via=example.org", "📌 No opening yet"},
		{"100", "400", "", forumRoom, "#cosmos-help"},
		{"100", "450", "", "", ""},
		{"100", "999", "", "", ""},
		{"999", "401", "", "", ""},
	} {
		address, label, ok := lc.matrixLink(test.guild, test.channel, test.message)
		assert.Equal(t, test.address, address, "%s/%s", test.channel, test.message)
		assert.Equal(t, test.label, label, "%s/%s", test.channel, test.message)
		assert.Equal(t, test.address != "", ok, "%s/%s", test.channel, test.message)
	}
	for input, expected := range map[string]string{
		"https://matrix.to/#/!post:example.org?via=example.org":        "<#401>",
		"https://matrix.to/#/!post:example.org/$reply?via=example.org": "https://discord.com/channels/100/401/601",
		"https://matrix.to/#/!post:example.org/$other":                 "https://matrix.to/#/!post:example.org/$other",
		"https://matrix.to/#/!forumindex:example.org":                  "<#400>",
		"https://matrix.to/#/!forumindex:example.org/$reply":           "https://matrix.to/#/!forumindex:example.org/$reply",
		"https://matrix.to/#/!nowhere:example.org":                     "https://matrix.to/#/!nowhere:example.org",
	} {
		assert.Equal(t, expected, plainLinks(input), "%q", input)
	}

	forgetForum(lc)
	lc.forum.token = "another"
	_, _, ok := lc.matrixLink("100", "401", "")
	assert.False(t, ok, "a wrong token must be refused")
}
