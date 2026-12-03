# VOIDAI feature matrix

VOIDAI and VOIDAI BOT share one feature surface. The Android BOT module points
at the production `app` source set, both iOS targets use the same `VOIDAI`
sources, and both desktop builds use the same Python client. The only product
difference is the start surface: VOIDAI opens normally, while VOIDAI BOT starts
with BOT mode enabled.

## Same features in both packages

| Feature | VOIDAI | VOIDAI BOT | Where |
|---|---|---|---|
| Chat and 11 PHB modes | Yes | Yes | Mobile, iOS, desktop, CLI |
| Live research with sources | Yes | Yes | `/research`, research mode |
| Image generation | Yes | Yes | Image Maker, `/image` |
| Image understanding | Yes | Yes | Gallery photo, `/vision` |
| Voice input/output | Yes | Yes | Mic, TTS, continuous voice |
| Attachments | Yes | Yes | Images on mobile; text/images on desktop and CLI |
| History and Supabase sync | Yes | Yes | Conversations sidebar |
| Conversation search | Yes | Yes | Sidebar search |
| Share/export Markdown | Yes | Yes | Sidebar export, CLI `/export`, desktop `/export` |
| Retry last turn | Yes | Yes | Message RETRY, CLI `/retry`, desktop `/retry` |
| PHB memory | Yes | Yes | Memory, sync, recap |
| Builder/Simulator | Yes | Yes | Builder tab, 3D/4D/5D, SIM LAB |
| Protein Studio | Yes | Yes | Protein tab, `/fold`, `/design` |
| BOT OPS | Yes | Yes | BOT OPS panel, `/botops` |
| Weather/time/wiki/convert | Yes | Yes | Natural language and commands |
| Synchronized feature list | Yes | Yes | `/features` in app, desktop, CLI |
| Separate install | Yes | Yes | APK, unsigned IPA, desktop archives |

## Grok-style comparison

This is a Grok-style assistant surface, not an xAI Grok client.

| Grok-style capability | VOIDAI status |
|---|---|
| Conversational assistant with selectable reasoning depth | Supported through 11 PHB modes |
| Live web research with sources | Supported |
| Image generation | Supported |
| Image understanding | Supported |
| Voice conversation | Supported |
| File and image attachments | Supported |
| Conversation history and search | Supported |
| Share/export and retry | Supported |
| Long-term memory | Supported through PHB memory |
| Native X/Twitter search | Not included |
| Image editing/inpainting | Not included |
| Projects, team spaces, collaboration | Not included |
| xAI Grok account or API | Not included |

## Grok Bot-style operations

BOT OPS is the VOIDAI BOT operations surface. It is available in the shared
mobile/iOS UI from the BOT OPS toolbar button or `/botops`.

| Grok Bot capability | VOIDAI BOT status |
|---|---|
| Multiple specialist teammates | Supported: up to 8 teammates with role, mode, and local memory |
| Task queue | Supported: queue, run, copy, delete, and retry tasks |
| Human-in-the-loop approvals | Supported: approval tasks wait for APPROVE + RUN |
| Reusable skills | Supported: save and run repeatable instructions |
| Scheduled routines | Supported while the app is open; optional HTTPS runner for persistent execution |
| Memory | Supported: each teammate keeps a bounded local memory |
| Connector status | Supported: Slack, Notion, Drive, Teams, email, calendar, and MCP/HTTP status |
| Connector credentials | Server-side only; BOT OPS never stores account tokens |
| Persistent cloud desktop | Not included as a hosted VM; the optional runner URL is the extension point |
| App sign-ins and browser control | Not included; a connected runner must provide and confirm those actions |
| xAI Grok account or API | Not included |

BOT OPS tasks use the existing VOIDAI Worker chat route. If a runner URL is set,
tasks are POSTed to that HTTPS endpoint with `{kind, bot, task, messages}` and
the runner must return `{ok, output}`. Routines run on a 30-second local tick
while VOIDAI BOT is open. The app does not claim 24/7 execution without a
runner.

The app uses the existing VOIDAI Cloudflare Worker and Supabase project. No xAI
key, provider key, or gate key is embedded in any package.
