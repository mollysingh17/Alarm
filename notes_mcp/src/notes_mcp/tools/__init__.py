from .notes import add_item, clear_expired, cross_off, delete_item, edit_item, read_notes
from .routines import add_routine, read_routines, remove_routine

ALL_TOOLS = [
    read_notes, add_item, cross_off, delete_item, edit_item, clear_expired,
    read_routines, add_routine, remove_routine,
]