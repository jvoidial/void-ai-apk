# Continuity engine 0.1

`python-src/voidai/continuity.py` composes the local PHB layers, symbolic
workspace, thresholds, and Nora continuity state into one persisted view.

```bash
voidai continuity
voidai continuity tick "Remember the plan: keep the thread."
voidai continuity context "what do you remember?"
voidai continuity detail
voidai continuity reset
```

The state lives at `VOIDAI_HOME/users/<id>/continuity.json` with `0600`
permissions. It contains the turn count, a bounded continuity score, the six PHB
layers, the top voxels, attention, thresholds, a compact Nora summary, and the
last sixteen narrative entries.

`chat.answer()` and `VoidBot` call `continuity.record()` after their existing
PHB, Nora, and workspace updates. `continuity.context()` returns a prompt block
only when the user asks about memory, earlier turns, the thread, or continuity.
It recalls matching narrative entries and prefers the newest entry when two
memories carry conflicting codes. The block is capped at 1,200 characters so it
cannot inflate a Worker request.

```python
from voidai.sdk import VoidAIClient

client = VoidAIClient()
client.continuity.tick("Remember the thread.", reply="I will.", user="alice")
client.continuity.status("alice")
client.continuity.context("what do you remember?", user="alice")
client.continuity.detail("alice")
client.continuity.reset("alice")
```

The desktop client exposes the same view:

```bash
voidai-desktop --continuity
voidai-desktop --check   # reports continuity_engine = 0.1
```

## Boundaries

This is a **symbolic state tracker**, not consciousness, sentience, feelings,
or superintelligence. The continuity score is a bounded control metric, not an
intelligence score and not a path to superintelligence.

The “humans use 10% of their brain” claim is a myth. Humans use essentially all
of the brain, and 100% activity is normal, not a superpower. No amount of
symbolic state accumulation changes that.

The engine is local-only. It makes no network request and does not send state to
the Worker, Supabase, or any third party.
