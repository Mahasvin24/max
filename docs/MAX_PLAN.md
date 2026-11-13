# Max: Product and Implementation Plan

> **Status:** Product scope baseline; first implementation milestone completed locally.
> Most capabilities below remain targets. See the implementation status for what exists.
> The user explicitly authorized the durable goals/tasks milestone; this does not
> authorize implementation of the remaining product or deployment.
>
> **Decision baseline:** User interview, November 12, 2026.

## How we will develop this document

Maintain one canonical document and develop it in parts. Review each part before
expanding the next. Preserve settled decisions; identify proposals and unresolved
details explicitly rather than turning recommendations into requirements.

| Part | Contents | Status |
| --- | --- | --- |
| 1 | Product contract, scope, behavior, and permissions | Interview baseline; first milestone explicitly authorized |
| 2 | Current implementation, reusable foundations, gaps, and target architecture | Research collected; detailed section not written |
| 3 | Data model, evidence, progress queries, memory, and retention | Goals/tasks/history foundation implemented; broader design pending |
| 4 | Collaborative planning, agent tools, proactive scheduling, and delivery decisions | Foreground work tools implemented; planning/scheduling pending |
| 5 | Google Calendar and Baileys integration contracts | Research collected; detailed section not written |
| 6 | macOS/iPhone feature scope, shared code, attendance, and trial distribution | macOS Goals workspace implemented; iPhone and attendance pending |
| 7 | Implementation milestones, validation, deployment, operations, and costs | First milestone acceptance documented; deployment pending |

Later parts may reveal questions that require revising Part 1. Record those
changes explicitly. Do not describe a candidate library or architectural sketch
as a settled implementation choice.

## Implementation status — November 12, 2026

[Milestone 1: durable goals and tasks](WORK_MILESTONE.md) is implemented and
verified locally. Chat and the macOS Goals workspace share persistent goals,
standalone/linked tasks, precise deadlines, explicit outcomes, and change history.
Records survive conversation deletion and restarts. Automated checks passed
(72 backend tests, 36 Swift tests, and an Xcode build), along with a synthetic
live Claude acceptance check using a temporary database.

This is not the full planning or accountability system. Formal draft plans,
trends/baselines, automatic task reminders, calendar/time-blocking integration,
WhatsApp, the iPhone app, attendance, memory consolidation, and deployment remain
future work. The live acceptance run consumed approximately 100k input tokens by
the user's measurement; model usage instrumentation and context/tool selection
need attention before expanding the tool surface. Details and limitations are in
the milestone document.

## Part 1 — Product contract

### 1.1 Purpose

Max is a supporting pillar for following through on school, work, routines,
goals, and productivity. It should prevent intentions from quietly disappearing
and help the user make sustained progress toward goals they chose.

Its relationship is best understood as **a good friend with high expectations**.
It remembers what matters, helps make plans, notices when they slip, and works
with the user to recover. Harshness and rigid policing would undermine continued
use. The user wants supportive accountability, including occasional mild
disappointment, without guilt or an overly strict tone.

The goal is useful day-to-day involvement, not a high volume of messages. An
outreach message should have an identifiable purpose connected to a commitment,
goal, event, preparation, outcome, useful suggestion, or agreed review.

### 1.2 What success means

- Goals remain visible and connected to actionable plans instead of being forgotten.
- Max and the user turn goals into tasks, milestones, and deadlines together.
- Reminders reduce forgotten commitments and missed opportunities to act.
- Follow-through trends improve, or remain within an agreed acceptable range.
- Max helps reschedule or reconsider work when the original plan no longer fits.
- Memory and continuity make Max feel like one assistant across interfaces.
- The system is useful enough in a personal trial to justify maintaining it.

The user described routine completion around 90–95% or higher as an example of a
healthy baseline. **This is not a universal configured threshold.** Each routine
has an acceptable baseline developed with Max in conversation. Small dips within
a healthy range should not trigger unnecessary concern.

The exact trend windows, outcome measures for individual goals, and evaluation
criteria still need to be specified in Parts 3 and 7. Routine adherence alone is
not a complete measure of progress toward every goal.

### 1.3 Product scope

| Area | Intended capability |
| --- | --- |
| Goals | Record goals, develop plans collaboratively, connect relevant work, and review progress |
| Tasks | Add conversationally, associate with goals where appropriate, plan work, remind, and record outcomes |
| Routines | Understand recurring commitments, completion history, acceptable baselines, and trends |
| Events | Read Google Calendar, prepare and remind appropriately, follow up, and add actual events |
| Planning calendar | Show task time blocks alongside relevant events inside Max |
| Proactivity | Choose future wakes, perform fallback checks, and initiate purposeful conversations |
| Memory | Strong detailed recall over the past 24 hours and maintained long-term understanding |
| Communication | Separate WhatsApp and app conversations with shared understanding |
| Phone | Full core product interface plus local location-based attendance classification |
| Mac | Full core product interface plus existing desktop screen-time/break functionality |

This expands the earlier routine-focused product. Goals, one-off tasks, and
events are part of the intended useful product, not optional replacements for
routine work. They are not all implemented today.

### 1.4 How plans become commitments

Planning is a conversation. Max may propose a plan or ask the user to propose
one. They refine the plan until they reach a finalized agreement.

The intended workflow must preserve unfinished planning across messages and
interruptions. A suggestion must remain distinguishable from an accepted
commitment. Once a plan is agreed, Max can manage appropriate reminders and
check-ins without repeatedly asking permission for each internal scheduling
decision.

Max may help split a goal into manageable work and propose milestones and
deadlines. It must not silently change the goal when progress becomes difficult.
Changing the plan should be discussed rather than disguising slippage by
rewriting the intended outcome.

**Candidate, not decision:** LangGraph was suggested as a possible way to make
planning formal and stateful. The requirement is durable planning state; the
framework choice remains for the architecture/workflow parts.

### 1.5 Authority and boundaries

| Action | Product decision |
| --- | --- |
| Choose when to wake, check, or remind | Allowed independently, within communication rules |
| Start a useful conversation | Allowed when it has a purpose and timing permits |
| Propose a plan, task breakdown, deadline, or alternative time | Allowed |
| Finalize a collaboratively developed plan | Requires agreement reached in conversation |
| Change the user's goals | Requires the user's agreement |
| Add an actual Google Calendar event | Allowed; exact disambiguation and creation rules belong in Part 5 |
| Move an existing calendar event | Requires the user's instruction/agreement |
| Remove Google Calendar events | No autonomous deletion; no delete capability is planned for the agent |
| Automatically record positive attendance from phone detection | Allowed; counts as attended |
| Automatically mark an event missed because attendance was not detected | Not allowed; leave unknown |
| Accept the user's report or correction | Trust it; it takes precedence over inference |

The Google Calendar permission decision does not authorize filling the external
calendar with task work blocks. Those belong in Max's own planning calendar.

### 1.6 The daily loop

Max should combine several reasons to wake: an explicitly chosen next check,
an upcoming commitment, a relevant deadline, an agreed follow-up, or the fallback
heartbeat. If no next wake has been scheduled and 30 minutes have elapsed, it
should wake and assess whether anything needs attention.

A wake is an internal assessment, not a requirement to contact the user. Max
should inspect relevant state, decide whether action is useful, and either act,
schedule a later check, retain a topic for later, or remain silent.

The scheduler must distinguish the time to reconsider an issue from the time to
deliver a message. A future wake such as "check this again in 15 minutes" should
be possible without the user explicitly requesting it each time.

Examples of purposeful outreach include:

- Checking shortly before planned work whether the user is ready to start.
- Helping find another time if they decide not to work on it.
- Reminding them about an event or unfinished commitment.
- Asking afterward how something they prepared for went.
- Bringing a sustained change in follow-through into conversation.
- Offering a relevant suggestion grounded in a goal or current circumstances.

The agreed recurring review pattern includes an optional morning planning
check-in and a weekly goal review. Exact scheduling is a later configuration
detail, not a fixed time chosen by this document.

### 1.7 Communication timing and deferred topics

Unsolicited messages must be held:

1. From **11:00 PM to 7:30 AM**.
2. During **timed events on the user's personal Google Calendar**, irrespective
   of whether Google labels them busy or free. The user treats those events as
   busy. **All-day events do not suppress messages.**
3. During task work blocks in Max's internal planning calendar, for unrelated
   outreach.

These rules govern initiated outreach, not a refusal to answer a user who starts
a conversation. Event cancellations, timezone handling, overlapping blocks,
freshness of calendar data, and any explicit reminder exceptions need precise
rules in Parts 4 and 5.

When a restriction ends, Max should reassess whether a held topic is still
useful. It must not flush an accumulated backlog automatically. Topics may be
updated, merged, dropped, or brought up in a later conversation.

A maintained collection of topics with reasons and relevance windows is a
proposed implementation approach. The product requirement is purposeful,
reassessed follow-through; the exact queue or memory representation is not yet
settled.

After an ordinary unanswered check-in, Max may follow up once more. It can bring
the subject up naturally when the user later responds. Silence is not proof
that the commitment was missed. **Persistent bedtime reminder sequences were
explicitly dropped from scope.**

### 1.8 Data, progress, and evidence

The platform should collect structured information about commitments and
outcomes, link relevant tasks to goals, and derive trends. Max then uses a query
layer to retrieve that information for decisions and conversation.

This requires more than an archive of chats. The data model must distinguish
intentions, accepted plans, scheduled activities, observed outcomes, and unknown
status. Trend calculations should come from defined queries rather than an LLM
estimating percentages from conversation fragments.

Task intake is conversational. **Automatic school-assignment imports are not
part of this scope.** Max may ask afterward whether work was completed. It should
trust the user's report rather than ask them to prove ordinary completion.

The phone evaluates event attendance locally using location and event context.
The user's chosen rule is simple: **if they show up, count them as attended**.
There is no requirement to remain for most of the event. Otherwise, attendance
remains unknown; location does not automatically produce an absent record.

The phone should synchronize the attendance outcome to the internal calendar.
This does not require uploading a raw movement history. Exact arrival detection,
event-location matching, offline synchronization, correction handling, and
minimal source metadata belong in Parts 3 and 6.

### 1.9 Memory and continuity

The memory requirement is strong recall of details from the past 24 hours plus
useful, maintained long-term recall. **Twenty-four hours is not a deletion TTL.**

The proposed structure, to be detailed in Part 3, is:

- Recent conversational evidence that can be retrieved accurately.
- Durable records of goals, tasks, plans, commitments, preferences, and relevant facts.
- Outcome history and derived trends, rather than unsupported impressions.
- Searchable older conversations and source references while retained.
- Consolidation and correction so current understanding does not remain stale.

Older conversations may eventually be deleted after useful information is
extracted. The user prefers retaining original messages when storage permits.
No exact retention duration or storage-triggered cleanup policy is approved yet.
Consolidation must not be confused with immediate source deletion.

WhatsApp and app conversations have **separate transcripts but shared
understanding**. A goal or commitment discussed in one must be available in the
other. Transcript cloning is not required. Different interfaces must not feel
like different personal assistants.

Memory focuses on school, work, routines, goals, and productivity. Broad
health/relationship coaching was not selected as the product's memory scope.

### 1.10 Interfaces and calendar responsibilities

WhatsApp uses **Baileys**, with a **separate number and contact for Max**. The
official Business Cloud API/template approach was superseded by this decision.
The user selected this after research into OpenClaw's linked-device approach.
That decision does not imply adopting the rest of OpenClaw.

The macOS and iPhone apps should expose the core product: chat, routines, goals,
tasks, planning/calendar views, and progress. The iPhone additionally handles
attendance sensing/classification. **Desktop screen-time/break functionality
stays Mac-only.**

Google Calendar provides external events. Max can add actual events, but task
time blocks belong in the internal calendar. A wholesale duplicate external
calendar is not a requirement. Caching events for reliable operation is an
engineering concern separate from creating duplicate user-visible events.

### 1.11 Trial, costs, and reliability expectations

The droplet should handle the primary logic. The phone and Mac are interfaces;
the phone also provides local attendance outcomes. Running the core agent must
not depend on the Mac being online.

The hosting target is **approximately $10/month for the Droplet**, not an all-in
hard ceiling. The model allowance reported by the user is approximately
**35 million tokens per month**. Usage should be measured; the product should
not assume the allowance is infinite or deliberately consume it.

The user will initially rebuild/reinstall the iPhone app using free development
provisioning. Paid Apple Developer membership is deferred until the product
proves useful enough. Weekly rebuilds are an accepted trial inconvenience.

Research constraint: free Apple signing supports background modes but not APNs
remote push capability. The trial can use WhatsApp for background conversational
delivery, foreground app synchronization, and locally scheduled notifications
where appropriate. Do not promise that newly generated server messages can
reliably push into the suspended Max app under free signing. This constraint
does not merge WhatsApp and app transcripts.

For a model outage or exhausted quota, the user accepted a failure notification
and the recommendation to keep delivering already-agreed reminders when they
do not require model inference. Discretionary AI outreach can pause. Delivery
fallbacks and connection-loss reporting need a concrete contract in later parts;
notifications must not depend solely on the failed component.

The iPhone must use supported location/background mechanisms. The product must
not depend on a continuously running iOS process or guaranteed immediate upload.
Lack of a signal remains unknown, consistent with the attendance decision.

### 1.12 Explicit exclusions and unresolved details

**Excluded from this scope:**

- Automatic school-assignment imports.
- Persistent bedtime reminder escalation.
- Automatically rewriting goals or moving/removing external events.
- Publishing task work blocks into Google Calendar.
- Required WhatsApp/app transcript mirroring.
- A phone equivalent of the desktop screen-time/break feature.
- Paid Apple membership as an initial trial prerequisite.
- Replacing Max wholesale with OpenClaw.

**Deferred design details, not silently approved requirements:**

- Data entities, task/goal linking, trend denominators, and treatment of unknowns.
- Planning states, agreement detection, and whether LangGraph is justified.
- Exact wake arbitration, reminder exceptions, topic expiry, and delivery routing.
- Google Calendar write safeguards and synchronization behavior.
- Baileys pairing, reconnection, delivery records, and separate-number setup.
- Location matching and event arrival rules, with positive-only attendance inference.
- Long-term retrieval quality, consolidation, correction, and source retention policy.
- App navigation, cross-platform sharing, and offline editing behavior.
- Deployment sizing, lightweight access protection, backups, and failure reporting.
- Concrete trial scenarios and criteria for deciding the product is convincing.

### 1.13 Research references for later parts

These are source notes, not a substitute for the detailed integration designs.
Recheck changeable platform constraints before implementation.

- [OpenClaw WhatsApp integration](https://docs.openclaw.ai/channels/whatsapp):
  linked-device operation, deployment patterns, and runtime considerations.
- [Baileys](https://github.com/WhiskeySockets/Baileys): underlying WhatsApp Web
  library; an unofficial integration rather than the Business Cloud API.
- [Apple geographic monitoring](https://developer.apple.com/documentation/corelocation/monitoring-the-user-s-proximity-to-geographic-regions)
  and [background location](https://developer.apple.com/documentation/corelocation/handling-location-updates-in-the-background):
  event-driven phone sensing and lifecycle limits.
- [Apple supported capabilities](https://developer.apple.com/help/account/reference/supported-capabilities-ios)
  and [developer account limits](https://developer.apple.com/help/account/basics/about-your-developer-account):
  free trial signing, background modes, push capability, and provisioning limits.
- [Google Calendar scopes](https://developers.google.com/workspace/calendar/api/auth):
  permission design; restricting Max's tools is separate from OAuth scope breadth.
- [DigitalOcean Droplet pricing](https://www.digitalocean.com/pricing/droplets):
  hosting sizing and cost inputs; actual combined backend/Baileys resources must
  be measured.

## Next installment — Part 2

Map the target product to the current repository, then propose component
boundaries and a data flow. Separate implemented behavior from gaps. Explain
which Swift code can be shared and which phone services are new. Do not choose
frameworks, database schema, or deployment machinery solely to fill this outline.
