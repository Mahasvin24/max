# Max cleanup and release decisions

The release implements one chat and four tabs across Mac and iPhone. Paths and records below are owned by Max unless a label identifies Google Calendar or Telegram.

| Decision | Implemented behavior |
| --- | --- |
| Navigation | Chat, Tasks, Goals and Calendar. Calendar shows versioned plan proposals and labels Max work blocks separately from Google events. Trends are available from the relevant feature. |
| Deadlines | Both hard and soft deadlines remain optional. Date-only and exact deadlines keep their original precision. Bounded repeats use dated task instances with shared history rules. |
| Conversation | Mac, iPhone and Telegram share one timeline. Model context and raw chat search use a rolling 24 hours, with a 96 KiB ceiling for unusually large transcripts. Six-hour compaction persists a retryable cursor. |
| Memory | Short-term memory expires at local midnight unless given an explicit expiration. Long-term memory requires user evidence. Forgetting a saved fact suppresses its source and affected summaries from future recall. |
| Data management | Settings shows the impact of clearing archived chat or grouped work data. Saved facts have their own controls. Work clearing includes plans, Max blocks, related wakes and history. Chat stays individually non-deletable. |
| Wake schedule | A six-hour heartbeat, timed deadlines 30 minutes ahead, date-only deadlines at 9 AM local, and one workload check each week when at least three eligible tasks are due over the upcoming week. Max can schedule bounded follow-ups and snooze task nudges until one recheck. |
| Outreach | The scheduler supplies reasons and evidence. Only the model can author wake messages. Quiet hours are 11 PM to 7:30 AM. A requested reminder can run during quiet hours and can be retried until the earlier of its expiry or one hour after its due time. |
| Calendar authority | Max can move an open task's work block into free time. A background Google move requires fresh primary-calendar details, ownership, a complete guestless attendee list, an ordinary timed event and its current version. Other moves use a confirmation proposal. |
| Tool discovery | Rank applicable feature tools by names, descriptions, examples and synonyms. Start with up to ten feature tools per chat message or five per background wake, plus the shared wake, memory and search tools. A search can surface more tools within the same turn. |
| Hosted reset | Use a new SQLite file and generation. Keep the old store and rollback snapshot private. Fence old native clients and Telegram updates. Reconnect Google through OAuth and rebuild its cache. |

## Research applied

- OpenClaw's compaction and provenance documentation informed the checkpoint cursor and the boundary between retained original chat and reusable facts. [Compaction](https://docs.openclaw.ai/concepts/compaction) · [Memory provenance](https://docs.openclaw.ai/concepts/memory-provenance)
- Muse's memory controls informed separate scopes for chat and saved memories. LongMemEval and Letta informed source-aware corrections, time-sensitive fact recall and bounded working context. [Muse data controls](https://www.meta.com/help/superintelligence/2225571704857152/) · [LongMemEval](https://arxiv.org/abs/2410.10813) · [Letta](https://docs.letta.com/)
- OpenClaw's scheduler helped distinguish a model wake from its delivery decision. The outbox follows idempotent retry guidance and retains uncertainty after transport initiation. [OpenClaw scheduling](https://docs.openclaw.ai/automation/cron-jobs) · [AWS idempotent retry guidance](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)
- Google Calendar's event properties and conditional updates enforce authority at write time. [Event resource](https://developers.google.com/workspace/calendar/api/v3/reference/events) · [Conditional updates](https://developers.google.com/workspace/calendar/api/guides/version-resources)
- The configured gateway completed an ordinary synthetic tool call when offered Claude's BM25 search and a deferred fixture tool. Its response omitted both the server search call and the search result blocks. Native deferred search therefore stays disabled. Tool and transcript search are local to Max. [Claude tool search protocol](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool)

The original scope and decisions remain available in the [approved plan](https://chatgpt.com/space/page_c88de20f813c819186b93bc6cdc374ef) and [memory research notes](https://chatgpt.com/space/page_75296062ba808191a68555ab0ebd26b6).

## Verification

The local rehearsal uses a fresh SQLite store and simulated upstream services. It covers switching database generations, reading and clearing the chat archive, preserving saved facts, clearing work data, detecting a stale calendar version, quiet hours, task snoozes, provider outages, and an uncertain delivery. Both Xcode targets compile and the Swift state tests run without a live backend.

A separate live-gateway fixture sent synthetic text from a disposable local store. Chat saved its acceptance and reply, the empty-workspace heartbeat stayed quiet, and a requested reminder was delivered once to the app queue. Across the three turns, six provider calls reported 17,866 total input tokens when adding ordinary input, cache reads and cache creation. The total covers all six fixture requests.

## Hosted rollout

On December 17, 2026, revision `621b2a8` was activated with a new SQLite file and generation. The previous store was backed up to `/var/backups/max/clean-cutover.GRjyiX` on the host. Public HTTPS confirmed the new generation, a stale header received 409, and the fresh workspace had no chat, tasks, goals or work blocks. The hosted heartbeat completed silently. The Telegram bridge connected, and the backend discarded a synthetic pre-cutover update.

Google Calendar awaits fresh OAuth consent. The delivery tests used synthetic local data. The native app checks covered both Xcode builds and 30 Swift tests. The iPhone build used the simulator SDK. The committed backend passed 51 tests from its release archive.
