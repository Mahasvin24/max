"""Help text for the callable schemas in tool_registry."""
from collections import namedtuple

Reference = namedtuple('Reference', ('example', 'output', 'authority'), defaults=('',))
REFERENCE = {
    'search_tools': Reference('Find a way to reschedule an event.', 'Newly loaded tool names and a query hint.'),
    'search_memory': Reference('What time of day do I like to study?', 'A bounded list of saved facts, IDs, scopes, and expiries.'),
    'search_transcript': Reference('Find my recent message mentioning the library.', 'Matching user or assistant rows with source and time. Searches the last 24 hours.'),
    'remember_context': Reference('Until Friday, remember that the lab is closed.', 'Saved memory ID.',
                                  'Requires a recent, unsuppressed user message. Use a topic key to update the same fact.'),
    'forget_context': Reference('Forget my old study location.', 'Status.', 'Requires a user request. Suppresses source evidence and affected summaries.'),
    'list_wakeups': Reference('What reminders are scheduled for the next two days?', 'Wake IDs, reasons, times and outcomes.'),
    'schedule_wakeup': Reference('Remind me at 5 PM to return the book.', 'The persisted wake, due time and expiry.',
                                 'Explicit reminders require a user request. A wake may schedule one bounded follow-up check.'),
    'cancel_wakeup': Reference('Cancel the library reminder.', 'Wake ID and cancellation status.',
                               'Only a user turn may cancel a requested reminder.'),
    'snooze_task_wakeups': Reference('Snooze nudges for the research outline until tomorrow morning.', 'Task ID and snooze expiry.',
                                     'Affects automatic checks only. Schedules one recheck.'),
    'decide_wake': Reference('During a heartbeat, stay quiet when there is no useful update.', 'A recorded decision or an error.',
                             'Use model-authored copy and report confirmed changes. Only available during wakes.'),
    'get_goal_trends': Reference('How has my research goal progressed this month?', 'Goal-scoped task and deadline trends.'),
    'list_goals': Reference('Which goals are active?', 'A page of goal records and total count.'),
    'list_tasks': Reference('Which Math108a tasks are still open?', 'A page of task records and total count.'),
    'get_task': Reference('Is my homework task done?', 'Task status, deadlines, and stored completion evidence.', 'Look up the task ID first.'),
    'get_task_trends': Reference('Have I missed more hard deadlines in the last month?', 'Area totals, deadline outcomes, and weekly task activity.'),
    'get_task_workload': Reference('How many tasks are due over the next week?', 'Daily counts, nearest deadlines, and up to 50 task records.'),
    'find_task_time': Reference('Find one hour for the research outline before its deadline.', 'Open time suggestions and Calendar coverage.',
                                'Read the task first. Does not reserve time.'),
    'get_work_history': Reference('When did I reopen the chapter task?', 'A page of recorded changes with attributed evidence.'),
    'create_goal': Reference('Add a goal to finish the literature review.', 'The saved goal.', 'Requires explicit user intent. Check for duplicates.'),
    'create_tasks': Reference('Add Math108a - Complete homework 10.', 'The atomically saved task records.', 'Requires explicit user intent.'),
    'update_goal': Reference('Change the description of my research goal.', 'The updated goal and, for an autonomous edit, a receipt.',
                             'A wake may edit the description only.'),
    'update_task': Reference('Move the task’s soft target to Thursday.', 'The updated task and, for an autonomous edit, a receipt.',
                             'A wake may edit notes and soft deadlines. Hard deadlines and recorded outcomes require user direction.'),
    'goal_action': Reference('Archive the old course goal.', 'The goal after the requested action.', 'Requires explicit user direction.'),
    'task_action': Reference('I finished homework 10 yesterday.', 'The task and any recorded completion evidence.', 'Requires a user report or explicit direction.'),
    'list_calendar': Reference('What is scheduled tomorrow?', 'Google events and Max work blocks with timing and type.'),
    'get_calendar_trends': Reference('How much work time have I scheduled each week?', 'Four weeks of scheduled minutes and recorded attendance counts.'),
    'create_calendar_event': Reference('Add a library appointment tomorrow at noon for 30 minutes.', 'The created Calendar event.',
                                       'Requires explicit user intent and a Google Calendar connection.'),
    'move_work_block': Reference('Move my 1 PM research work block to a free slot later today.', 'Work block ID and a before/after receipt.',
                                 'Moves Max-owned work blocks for open tasks into free time.'),
    'propose_calendar_move': Reference('Move my Calendar event to tomorrow morning.', 'A guarded Google move receipt or an exact confirmation phrase.',
                                       'A wake may directly move a verified owned, guestless ordinary event. Other moves require confirmation.'),
    'list_plans': Reference('Show my draft and accepted plans.', 'Saved versioned plans.'),
    'show_plan': Reference('Show plan 4 before I confirm it.', 'Current version for review and its exact confirmation phrase.'),
    'propose_plan': Reference('Draft a plan for the first week of the project.', 'A versioned plan draft for review.', 'Commits only after exact agreement.'),
    'revise_plan': Reference('Revise plan 4 so the work block starts at 2 PM.', 'The revised version for review.', 'Requires the current version.'),
    'get_progress': Reference('What milestones are left for my active goals?', 'Goal, milestone and task status summary.'),
    'show_event_form': Reference('Help me schedule a seminar. I’ll fill in the time.', 'Draft ID and status.', 'The user submits the card.'),
    'show_task_form': Reference('Open a task form for my research outline.', 'Draft ID and status.', 'The user submits the card.'),
    'show_goal_form': Reference('Help me write a goal for the new quarter.', 'Draft ID and status.', 'The user submits the card.'),
}


def write_reference():
    from . import tool_registry

    entries = tool_registry.catalog(forms=True) | tool_registry.catalog(background=True)
    if set(entries) != set(REFERENCE):
        raise ValueError(f'Tool catalog and reference differ: {sorted(set(entries) ^ set(REFERENCE))}')
    print('# Max tool reference\n')
    print('Generated from the runtime registry. Regenerate with `PYTHONPATH=backend python -m agent.tool_reference`.\n')
    print('Tool errors return an `error` field. Use `search_tools` to ask for additional feature tools during a turn.\n')
    for index, (name, tool) in enumerate(sorted(entries.items())):
        reference = tool.reference
        schema = tool.schema.model_json_schema()
        required = set(schema.get('required', []))
        properties = ', '.join(f"`{key}`" + (' (required)' if key in required else '')
                               for key in schema.get('properties', {}))
        availability = 'Wake only' if name == 'decide_wake' else 'Chat and wakes' if tool.background else 'Chat only'
        print(f'## `{name}`\n\n{tool.description}\n')
        print(f'- **Example** · {reference.example}')
        print(f'- **Owner and availability** · {tool.owner}, {availability.lower()}. Effect is {tool.effect.lower()}.')
        print(f'- **Input** · {properties or "Empty object"}. Schema is `{tool.schema.__module__}.{tool.schema.__name__}`.')
        print(f'- **Result** · {reference.output}')
        if reference.authority:
            print(f'- **Required authority** · {reference.authority}')
        if index < len(entries) - 1:
            print()


if __name__ == '__main__':
    write_reference()
