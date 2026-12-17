# Max tool reference

Generated from the runtime registry. Regenerate with `PYTHONPATH=backend python -m agent.tool_reference`.

Tool errors return an `error` field. Use `search_tools` to ask for additional feature tools during a turn.

## `cancel_wakeup`

Cancel a pending wake based on the user’s request or a stale discretionary purpose.

- **Example** · Cancel the library reminder.
- **Owner and availability** · wakes, chat and wakes. Effect is change.
- **Input** · `id` (required). Schema is `features.wakes.wake_tools.WakeID`.
- **Result** · Wake ID and cancellation status.
- **Required authority** · Only a user turn may cancel a requested reminder.

## `create_calendar_event`

Create a real Google Calendar event when details and intent are clear. Never create task work blocks here.

- **Example** · Add a library appointment tomorrow at noon for 30 minutes.
- **Owner and availability** · calendar, chat only. Effect is change.
- **Input** · `start` (required), `end` (required), `title` (required), `location`. Schema is `features.calendar.calendar_tools.EventCreate`.
- **Result** · The created Calendar event.
- **Required authority** · Requires explicit user intent and a Google Calendar connection.

## `create_goal`

Save an explicitly requested or user-agreed goal. Assistant suggestions are not agreement. Query existing goals first. Preserve date-only target_date; leave an unspecified target unset.

- **Example** · Add a goal to finish the literature review.
- **Owner and availability** · work, chat only. Effect is change.
- **Input** · `title` (required), `description`, `target_date`. Schema is `features.work.work_models.GoalCreate`.
- **Result** · The saved goal.
- **Required authority** · Requires explicit user intent. Check for duplicates.

## `create_tasks`

Save 1–20 explicitly requested or user-agreed tasks atomically. Share the area and action (title) separately. Tasks can be standalone or linked to a known goal_id. Hard deadline: due_date or due_at. Soft target: soft_due_date or soft_due_at. Use date-only or a timezone-aware instant for each. For a bounded recurring request, save separately dated occurrences.

- **Example** · Add Math108a - Complete homework 10.
- **Owner and availability** · work, chat only. Effect is change.
- **Input** · `tasks` (required). Schema is `features.work.work_models.TaskBatch`.
- **Result** · The atomically saved task records.
- **Required authority** · Requires explicit user intent.

## `decide_wake`

Finish the wake. Notify with a relevant message or choose wait silently.

- **Example** · During a heartbeat, stay quiet when there is no useful update.
- **Owner and availability** · wakes, wake only. Effect is change.
- **Input** · `action` (required), `message`, `reason` (required). Schema is `features.wakes.wake_tools.Decision`.
- **Result** · A recorded decision or an error.
- **Required authority** · Use model-authored copy and report confirmed changes. Only available during wakes.

## `find_task_time`

Suggest time slots for an open task using accepted blocks and synced calendar, before the hard deadline when present. Pass a duration estimate and optionally local date and hour bounds. Slots are provisional if calendar_coverage is not synced. Does not reserve time.

- **Example** · Find one hour for the research outline before its deadline.
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `task_id` (required), `minutes` (required), `days`, `start_date`, `earliest`, `latest`. Schema is `features.work.work_tools.TaskTime`.
- **Result** · Open time suggestions and Calendar coverage.
- **Required authority** · Read the task first. Does not reserve time.

## `forget_context`

Remove a saved memory and suppress its source from model recall when the user asks to forget it.

- **Example** · Forget my old study location.
- **Owner and availability** · memory, chat only. Effect is change.
- **Input** · `memory_id` (required). Schema is `features.chat.memory_tools.Forget`.
- **Result** · Status.
- **Required authority** · Requires a user request. Suppresses source evidence and affected summaries.

## `get_calendar_trends`

Read four weeks of scheduled Google event time, Max work blocks and recorded attendance. Use attendance records for actual outcomes.

- **Example** · How much work time have I scheduled each week?
- **Owner and availability** · calendar, chat and wakes. Effect is read.
- **Input** · Empty object. Schema is `features.work.work_models.WorkInput`.
- **Result** · Four weeks of scheduled minutes and recorded attendance counts.

## `get_goal_trends`

Read follow-through and deadline outcomes for goal-linked tasks. Use a goal_id to focus on one goal.

- **Example** · How has my research goal progressed this month?
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `days`, `goal_id`, `area`. Schema is `features.work.work_tools.TaskTrends`.
- **Result** · Goal-scoped task and deadline trends.

## `get_progress`

Read current goal, milestone and task outcomes.

- **Example** · What milestones are left for my active goals?
- **Owner and availability** · plans, chat only. Effect is read.
- **Input** · Empty object. Schema is `features.work.work_models.WorkInput`.
- **Result** · Goal, milestone and task status summary.

## `get_task`

Check whether a task by ID is open, completed, or cancelled. Includes area, deadlines and recorded completion. Use list_tasks if the ID is unknown.

- **Example** · Is my homework task done?
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `task_id` (required). Schema is `features.work.work_tools.TaskID`.
- **Result** · Task status, deadlines, and stored completion evidence.
- **Required authority** · Look up the task ID first.

## `get_task_trends`

Read task creation and completion activity, hard and soft deadlines met or missed by due week (hard_due/soft_due), and currently overdue open tasks by area. Can filter by area or goal.

- **Example** · Have I missed more hard deadlines in the last month?
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `days`, `goal_id`, `area`. Schema is `features.work.work_tools.TaskTrends`.
- **Result** · Area totals, deadline outcomes, and weekly task activity.

## `get_task_workload`

Read upcoming dated open tasks and daily counts, including soft targets. Each task appears once at its next deadline. Does not estimate duration.

- **Example** · How many tasks are due over the next week?
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `days`, `area`. Schema is `features.work.work_tools.Workload`.
- **Result** · Daily counts, nearest deadlines, and up to 50 task records.

## `get_work_history`

Read source-backed changes and reported completion dates for a goal or task. History is not proof of current completion after a later reopening.

- **Example** · When did I reopen the chapter task?
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `entity_type` (required), `entity_id` (required), `limit`, `offset`. Schema is `features.work.work_models.HistoryQuery`.
- **Result** · A page of recorded changes with attributed evidence.

## `goal_action`

Record an explicitly reported goal completion, reopening, or archive. Closing a goal never changes its tasks. Preserve reported_date or timezone-aware reported_at if supplied; never infer completion.

- **Example** · Archive the old course goal.
- **Owner and availability** · work, chat only. Effect is change.
- **Input** · `reported_date`, `reported_at`, `action` (required), `goal_id` (required). Schema is `features.work.work_tools.ActGoal`.
- **Result** · The goal after the requested action.
- **Required authority** · Requires explicit user direction.

## `list_calendar`

Read Google events and internal task work blocks for a date range.

- **Example** · What is scheduled tomorrow?
- **Owner and availability** · calendar, chat and wakes. Effect is read.
- **Input** · `start` (required), `end` (required). Schema is `features.calendar.calendar_tools.Range`.
- **Result** · Google events and Max work blocks with timing and type.

## `list_goals`

Retrieve durable user goals across all conversations. Default active; status=all includes completed/archived. Search title/description with query. Read before edits or potentially duplicate creation. Do not supply goal_id or area.

- **Example** · Which goals are active?
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `status`, `goal_id`, `area`, `query`, `limit`, `offset`. Schema is `features.work.work_tools.GoalList`.
- **Result** · A page of goal records and total count.

## `list_plans`

List saved drafts and confirmed plans.

- **Example** · Show my draft and accepted plans.
- **Owner and availability** · plans, chat only. Effect is read.
- **Input** · Empty object. Schema is `features.work.work_models.WorkInput`.
- **Result** · Saved versioned plans.

## `list_tasks`

Retrieve durable tasks across conversations. Default open; status=all includes done/cancelled. Filter by exact area or goal_id; goal_id="none" selects standalone tasks. Search area, action, or notes with query. Follow limit/offset pagination.

- **Example** · Which Math108a tasks are still open?
- **Owner and availability** · work, chat and wakes. Effect is read.
- **Input** · `status`, `goal_id`, `area`, `query`, `limit`, `offset`. Schema is `features.work.work_models.WorkQuery`.
- **Result** · A page of task records and total count.

## `list_wakeups`

Read scheduled wakes, missed outcomes and due times. Use a range of at most 31 days.

- **Example** · What reminders are scheduled for the next two days?
- **Owner and availability** · wakes, chat and wakes. Effect is read.
- **Input** · `start` (required), `end` (required). Schema is `features.wakes.wake_tools.Range`.
- **Result** · Wake IDs, reasons, times and outcomes.

## `move_work_block`

Move an existing Max-owned task work block to a verified free time. Use its numeric block ID from list_calendar.

- **Example** · Move my 1 PM research work block to a free slot later today.
- **Owner and availability** · calendar, chat and wakes. Effect is change.
- **Input** · `block_id` (required), `start` (required), `end` (required). Schema is `features.calendar.calendar_tools.WorkBlockMove`.
- **Result** · Work block ID and a before/after receipt.
- **Required authority** · Moves Max-owned work blocks for open tasks into free time.

## `propose_calendar_move`

Move a verified owned guestless event on a wake, or return a specific confirmation phrase for the user.

- **Example** · Move my Calendar event to tomorrow morning.
- **Owner and availability** · calendar, chat and wakes. Effect is change.
- **Input** · `start` (required), `end` (required), `event_id` (required). Schema is `features.calendar.calendar_tools.Move`.
- **Result** · A guarded Google move receipt or an exact confirmation phrase.
- **Required authority** · A wake may directly move a verified owned, guestless ordinary event. Other moves require confirmation.

## `propose_plan`

Save a draft proposal for review. For rescheduling, use task_changes for deadlines and replaces_block_id on the new time block. This does not commit work.

- **Example** · Draft a plan for the first week of the project.
- **Owner and availability** · plans, chat only. Effect is change.
- **Input** · `title` (required), `goal`, `tasks`, `task_changes`, `milestones`, `blocks`. Schema is `features.calendar.plan_models.Draft`.
- **Result** · A versioned plan draft for review.
- **Required authority** · Commits only after exact agreement.

## `remember_context`

Save a user-stated fact. Use short_term with an expiry for temporary context, long_term for durable preferences. Correct a prior memory by memory_id.

- **Example** · Until Friday, remember that the lab is closed.
- **Owner and availability** · memory, chat and wakes. Effect is change.
- **Input** · `fact` (required), `topic` (required), `kind` (required), `expires_at`, `memory_id`, `user_message_id`. Schema is `features.chat.memory_tools.Remember`.
- **Result** · Saved memory ID.
- **Required authority** · Requires a recent, unsuppressed user message. Use a topic key to update the same fact.

## `revise_plan`

Replace the current draft with a new version and show it.

- **Example** · Revise plan 4 so the work block starts at 2 PM.
- **Owner and availability** · plans, chat only. Effect is change.
- **Input** · `plan_id` (required), `version` (required), `draft` (required). Schema is `features.calendar.plan_tools.PlanRevision`.
- **Result** · The revised version for review.
- **Required authority** · Requires the current version.

## `schedule_wakeup`

Schedule a future model turn with a private note. Use reminder only on explicit user request. Use check to assess later. Provide task_id for a task, or event_id and offset_minutes for a reminder before a synced event.

- **Example** · Remind me at 5 PM to return the book.
- **Owner and availability** · wakes, chat and wakes. Effect is change.
- **Input** · `kind` (required), `note` (required), `due_at`, `expires_at`, `task_id`, `event_id`, `offset_minutes`. Schema is `features.wakes.wake_tools.Wake`.
- **Result** · The persisted wake, due time and expiry.
- **Required authority** · Explicit reminders require a user request. A wake may schedule one bounded follow-up check.

## `search_memory`

Search saved temporary and lasting user facts.

- **Example** · What time of day do I like to study?
- **Owner and availability** · memory, chat and wakes. Effect is read.
- **Input** · `query` (required). Schema is `features.chat.memory_tools.Search`.
- **Result** · A bounded list of saved facts, IDs, scopes, and expiries.

## `search_tools`

Find additional tools by describing the intended action.

- **Example** · Find a way to reschedule an event.
- **Owner and availability** · tool search, chat and wakes. Effect is read.
- **Input** · `query` (required). Schema is `agent.tool_registry.SearchTools`.
- **Result** · Newly loaded tool names and a query hint.

## `search_transcript`

Search unredacted messages in the last 24 hours of the shared chat.

- **Example** · Find my recent message mentioning the library.
- **Owner and availability** · memory, chat and wakes. Effect is read.
- **Input** · `query` (required). Schema is `features.chat.memory_tools.Search`.
- **Result** · Matching user or assistant rows with source and time. Searches the last 24 hours.

## `show_event_form`

Open or update a calendar event form; the user submits it.

- **Example** · Help me schedule a seminar. I’ll fill in the time.
- **Owner and availability** · chat, chat only. Effect is draft.
- **Input** · `title`, `start`, `end`, `location`. Schema is `features.chat.chat_form_models.EventFields`.
- **Result** · Draft ID and status.
- **Required authority** · The user submits the card.

## `show_goal_form`

Open or update a goal form; the user submits it.

- **Example** · Help me write a goal for the new quarter.
- **Owner and availability** · chat, chat only. Effect is draft.
- **Input** · `title`, `description`, `target_date`. Schema is `features.chat.chat_form_models.GoalFields`.
- **Result** · Draft ID and status.
- **Required authority** · The user submits the card.

## `show_plan`

Show the exact saved version so the user can review it.

- **Example** · Show plan 4 before I confirm it.
- **Owner and availability** · plans, chat only. Effect is change.
- **Input** · `plan_id` (required). Schema is `features.calendar.plan_tools.PlanID`.
- **Result** · Current version for review and its exact confirmation phrase.

## `show_task_form`

Open or update a task form; the user submits it.

- **Example** · Open a task form for my research outline.
- **Owner and availability** · chat, chat only. Effect is draft.
- **Input** · `area`, `title`, `notes`, `due_date`, `due_at`, `soft_due_date`, `soft_due_at`, `goal_id`. Schema is `features.chat.chat_form_models.TaskFields`.
- **Result** · Draft ID and status.
- **Required authority** · The user submits the card.

## `snooze_task_wakeups`

Suppress proactive nudges for an open task until a specified time. Task deadlines and explicit reminders are unaffected.

- **Example** · Snooze nudges for the research outline until tomorrow morning.
- **Owner and availability** · wakes, chat and wakes. Effect is change.
- **Input** · `task_id` (required), `until` (required). Schema is `features.wakes.wake_tools.Snooze`.
- **Result** · Task ID and snooze expiry.
- **Required authority** · Affects automatic checks only. Schedules one recheck.

## `task_action`

Record explicitly reported completion, reopening, or cancellation of a known task. User reports are trusted. Preserve a reported date/time separately from recording time; use reported_date for yesterday without an exact time. Never infer completion from silence or a passed deadline.

- **Example** · I finished homework 10 yesterday.
- **Owner and availability** · work, chat only. Effect is change.
- **Input** · `reported_date`, `reported_at`, `action` (required), `task_id` (required). Schema is `features.work.work_tools.ActTask`.
- **Result** · The task and any recorded completion evidence.
- **Required authority** · Requires a user report or explicit direction.

## `update_goal`

Edit a known goal only as requested/agreed by the user. Read its ID first. Supply only changed fields; null target_date clears it. Never silently change a goal because progress slipped.

- **Example** · Change the description of my research goal.
- **Owner and availability** · work, chat and wakes. Effect is change.
- **Input** · `title`, `description`, `target_date`, `goal_id` (required). Schema is `features.work.work_tools.EditGoal`.
- **Result** · The updated goal and, for an autonomous edit, a receipt.
- **Required authority** · A wake may edit the description only.

## `update_task`

Edit a known task as requested/agreed. Read its ID first. Supply only changed fields; goal_id=null unassigns. To switch deadline precision explicitly clear the other field of that deadline.

- **Example** · Move the task’s soft target to Thursday.
- **Owner and availability** · work, chat and wakes. Effect is change.
- **Input** · `due_date`, `due_at`, `soft_due_date`, `soft_due_at`, `area`, `title`, `notes`, `goal_id`, `task_id` (required). Schema is `features.work.work_tools.EditTask`.
- **Result** · The updated task and, for an autonomous edit, a receipt.
- **Required authority** · A wake may edit notes and soft deadlines. Hard deadlines and recorded outcomes require user direction.
