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

The app uses the existing VOIDAI Cloudflare Worker and Supabase project. No xAI
key, provider key, or gate key is embedded in any package.
