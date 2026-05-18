from aiogram.fsm.state import State, StatesGroup


class UploadCVStates(StatesGroup):
    waiting_for_file = State()


class ProfileSettingsStates(StatesGroup):
    edit_name = State()
    edit_role = State()
    edit_years = State()
    edit_primary_stack = State()
    edit_secondary_stack = State()
    add_language_name = State()
    add_language_level = State()


class SearchSettingsStates(StatesGroup):
    edit_roles = State()
    edit_stop_words = State()
    edit_salary_min = State()
    edit_salary_max = State()
    add_blacklist_company = State()


class NotificationSettingsStates(StatesGroup):
    edit_quiet_from = State()
    edit_quiet_to = State()
    edit_digest_time = State()


class AccountStates(StatesGroup):
    confirm_delete = State()
