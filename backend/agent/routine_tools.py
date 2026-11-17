"""The same tools are available to conversational and scheduled agent turns."""
import json
from database import routines as db, night, memory, proactive
from routine_models import GroupInput, HabitInput, ActionInput, MemoryInput, SettingsInput, NightPlanInput, AgentMemoryInput, FollowUpInput, display_clock
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class SaveGroup(GroupInput):
    model_config = ConfigDict(extra='forbid')
    group_id: int | None = Field(default=None, description='Existing group id when editing. Omit only to create a new group.')


WEEKDAYS = ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')


class SaveHabit(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    group_id: int
    name: str = Field(min_length=1, max_length=100)
    weekdays: list[Literal['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']] = Field(
        min_length=1, max_length=7, description='Use weekday names, never weekday numbers.')
    medication: bool = False
    due_time: str | None = Field(
        description='User-confirmed AM/PM completion target, e.g. 9:00 AM. Ask if unknown; null only if the user explicitly wants no deadline.',
        pattern=r'(?i)^(?:0?[1-9]|1[0-2])(?::[0-5][0-9])?\s+(?:AM|PM)$')
    habit_id: int | None = Field(default=None, description='Existing habit id when editing. Omit only to create a new habit. This is separate from its group_id.')


class Remember(AgentMemoryInput):
    model_config = ConfigDict(extra='forbid')
    memory_id: int | None = Field(default=None, description='Existing memory id when correcting context. Omit only to create a new memory.')


class Forget(BaseModel):
    memory_id: int


class SearchMemory(BaseModel):
    query: str = Field(default='',max_length=200)
    include_episodes: bool = False


class RoutineLookup(BaseModel):
    history_days: int = Field(default=1, ge=1, le=7)


class CancelFollowUp(BaseModel):
    commitment_id: int


class Archive(BaseModel):
    kind: Literal['group','habit']
    identifier: int


class Reminder(BaseModel):
    group_id: int
    occurrence_ids: list[int] = Field(min_length=1)
    action: Literal['notify','wait']
    message: str = Field(default='',max_length=300)
    reason: str = Field(min_length=1,max_length=500)
    minutes: int = Field(default=20,ge=20,le=180)


class NightReminder(BaseModel):
    day: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    action: Literal['notify','wait']
    message: str = Field(default='',max_length=300)
    reason: str = Field(min_length=1,max_length=500)
    minutes: int = Field(default=20,ge=20,le=180)


DEFINITIONS = {
    'search_memory': (SearchMemory, 'Read dated short-term and long-term memory, optionally search historical user episodes. Inspect before corrections. Historical facts are not necessarily current; never re-save recalled material.'),
    'save_follow_up': (FollowUpInput, 'Persist an explicitly agreed check-back with a purpose, timezone-aware due time and expiry. Not a routine habit. Ask when timing is unclear. Inspect existing follow-ups before editing.'),
    'get_follow_ups': (None, 'Read pending promised check-backs and their IDs.'),
    'cancel_follow_up': (CancelFollowUp, 'Cancel a promised check-back when resolved or withdrawn.'),
    'get_routines': (RoutineLookup, 'Read groups, habits, today’s occurrences and settings. Set history_days only when an older day matters. Use search_memory for personal context.'),
    'save_routine_group': (SaveGroup, 'Create or rename a general grouping such as Morning or Night. Groups have no time window or deadline.'),
    'save_routine_habit': (SaveHabit, 'Create or edit a recurring habit. Edits must supply habit_id from get_routines. Use named weekdays (monday through sunday), not numbers. Ask about an unclear completion target before calling this tool. Never infer due_time from the group label. Flag medication habits.'),
    'save_routine_settings': (SettingsInput, 'Update routine timezone, quiet-hours end, and daily cutoff. Read current settings with get_routines first and preserve fields the user did not ask to change.'),
    'save_night_plan': (NightPlanInput, 'Configure the explicitly requested nightly wind-down start and bedtime goal, or disable it. This is a start cue, not a completion deadline on every habit. Do not invent chores or change habit targets or quiet hours.'),
    'archive_routine': (Archive, 'Remove a habit or group from future schedules and skip its pending occurrences.'),
    'routine_action': (ActionInput, 'Mark explicitly reported habits done, skip, or snooze occurrences until a timezone-aware timestamp. For wind-down snoozes use night_day and empty occurrence_ids; never complete habits from a wind-down cue or infer sleep.'),
    'remember_context': (Remember, 'Remember user-provided circumstances or standing preferences across chats. For sickness set pause_ordinary=true and expires_at to local midnight unless the user specifies a duration. This never pauses medication. To end the circumstance, remove/update the memory.'),
    'forget_context': (Forget, 'Clear a remembered circumstance or preference, including when the user says they feel better.'),
    'decide_routine_reminder': (Reminder, 'Notify about due incomplete occurrences, or wait and set the next check. Server enforces quiet hours, snoozes and 20-minute spacing. Supply a short actionable message when notifying.'),
    'decide_night_reminder': (NightReminder, 'Decide whether to nudge the current nightly wind-down session or wait. Encourage starting nightly care and being in bed before the goal; do not label the start as overdue or assume sleep. Bedtime, sickness pauses, snoozes and spacing are enforced.'),
}

TOOLS = [{'type':'function','function':{'name':name,'description':description,
          'parameters':schema.model_json_schema() if schema else {'type':'object','properties':{},'additionalProperties':False}}}
         for name,(schema,description) in DEFINITIONS.items()]


def instructions():
    return ('You share persistent routine context across all chats. Use tools for routine changes; never claim a change without tool success. '
            'Treat routines as recurring daily rituals grouped by part of day, not one-off reminders. '
            'Manage routine setup, edits, removal, context, and reminder settings through these chat tools; do not send the user to manual forms. '
            'Read existing routines first, reuse matching groups, default new habits to every day unless specified, and preserve unrelated fields when editing. '
            'Use Morning and Night as the default group names, not Evening. Groups are labels only, never scheduled windows. Completion targets belong to individual habits. '
            'An explicitly configured Night wind-down plan is a separate intention: start nightly care at its start time, aim to be in bed before its bedtime goal. '
            'The start cue is not a missed habit or deadline. Use the remaining Night habits to tailor a calm nudge; do not invent additional chores or medication instructions. '
            'Wind-down nudges cover ordinary nightly care; leave medication reminders to their configured targets. '
            'Stop wind-down nudges at bedtime; never infer the user is asleep or mark habits done automatically. If the user is going to bed, snooze tonight through bedtime. '
            'Before creating or scheduling a habit, ask a short clarifying question if the intended completion target is missing or ambiguous. '
            'Ask when the user aims to finish (complete by), rather than assigning a start time. Reminders may follow after that target depending on context and quiet hours; do not promise an exact alarm. '
            'Ask about any other information you need rather than guessing. A bare time such as 9 needs AM/PM clarification unless context resolves it. '
            'When clarification is needed, ask one concise question and end the turn; do not claim to have scheduled anything or call save_routine_habit yet. '
            'Never infer a deadline from a group name or the daily reminder cutoff. Only use null due_time if the user explicitly wants a flexible untimed habit. '
            'For an existing habit with no target, ask when the user aims to complete it before scheduling reminders. '
            'Use 12-hour AM/PM times in replies and notification text, never 24-hour clock times. '
            'When someone is sick, proactively remember it and pause ordinary reminders through the stated duration, default local midnight. '
            'Never pause medication from illness context alone; only an explicit user instruction permits medication snoozing. '
            'For medication, repeat only the configured habit; never invent dosing or missed-dose advice. '
            'A pause_ordinary memory is enforced automatically; no need to snooze each ordinary habit. '
            'Use the current local date/time to interpret today. Do not infer task completion. '
            'Remember only useful user-provided context, never guesses or unrelated sensitive details. '
            'If the user recovers, clear the sickness pause. '
            'Keep short-term circumstances separate from long-term preferences. Save useful explicit user facts immediately with remember_context; use memory_id to correct existing facts. '
            'Temporary exceptions have effective dates and expiration and override baseline preferences only during that period. '
            'Never convert your own messages, background decisions or retrieved memories into new user facts. '
            'Use schedule_wakeup for new reminders and promised check-backs; prose alone does not schedule them. Cancel resolved commitments. '
            'Notification requested means submitted to macOS, never seen or acknowledged by the user. '
            'Use search_memory for existing facts and list_wakeups to inspect upcoming jobs.')


def context():
    with db._connection() as conn:
        night_plan = night.plan(conn)
        pauses = [row['fact'][:160] for row in memory.active(conn, db.stamp(db.now_utc()))
                  if row['pause_ordinary']][:2]
    if night_plan:
        for field in ('start_time', 'bedtime_target'):
            night_plan[field] = display_clock(night_plan[field])
    return ('Background scheduling context. Do not infer completion. ' +
            f'End of today: {db.midnight()}. '
            'Night plan: '+json.dumps(night_plan, separators=(',', ':'))+'. '
            'Active routine pauses: '+json.dumps(pauses, separators=(',', ':'))+'. '
            'Use search_memory for relevant user context and list_wakeups for future checks.')


def execute(name, arguments, model='agent', allowed_occurrences=None, night_day=None, source_message_id=None):
    try:
        if name not in DEFINITIONS:
            raise ValueError('Unknown tool')
        schema = DEFINITIONS[name][0]
        values = schema.model_validate_json(arguments).model_dump() if schema else {}
        if name=='search_memory':
            return memory.for_agent(**values)
        if name=='get_follow_ups':
            return proactive.commitments()
        if name=='save_follow_up':
            return proactive.save_commitment(**values,source_message_id=source_message_id)
        if name=='cancel_follow_up':
            return proactive.cancel_commitment(**values)
        if name=='get_routines':
            state = db.snapshot(include_memory=False, **values)
            state.pop('memory', None)
            # Keep both reads and writes unambiguous for conversational edits.
            for habit in state['habits']:
                habit['weekdays'] = [WEEKDAYS[day] for day in habit['weekdays']]
            for field in ('quiet_end', 'cutoff'):
                state['settings'][field] = display_clock(state['settings'][field])
            return state
        if name=='save_routine_group':
            identifier=values.pop('group_id')
            return db.save_group(values,identifier)
        if name=='save_routine_habit':
            identifier=values.pop('habit_id')
            values['weekdays'] = [WEEKDAYS.index(day) for day in values['weekdays']]
            values = HabitInput.model_validate(values).model_dump()
            return db.save_habit(values,identifier)
        if name=='save_routine_settings':
            return db.save_settings(values)
        if name=='save_night_plan':
            return night.save(values)
        if name=='archive_routine':
            return db.archive(**values)
        if name=='routine_action':
            return db.act(**values)
        if name=='remember_context':
            identifier=values.pop('memory_id')
            return db.remember(values,identifier,source_message_id=source_message_id)
        if name=='forget_context':
            return db.forget(**values)
        if name=='decide_routine_reminder':
            if values['action']=='notify' and not values['message'].strip():
                raise ValueError('Notification requires a message')
            if allowed_occurrences is not None:
                values['occurrence_ids']=[i for i in values['occurrence_ids'] if i in allowed_occurrences]
            return db.decide(**values,model=model)
        if name=='decide_night_reminder':
            if night_day is not None and values['day'] != night_day:
                raise ValueError('Only the scheduled night session can be decided in this turn')
            if values['action']=='notify' and not values['message'].strip():
                raise ValueError('Notification requires a message')
            return night.decide(**values,model=model)
    except (ValueError, TypeError) as e:
        return {'error':str(e)}
