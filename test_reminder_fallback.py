"""A failing iCloud VTODO query must fall back to multiget, and never look like an empty list."""
import contextlib
import io
import json
from types import SimpleNamespace

import caldav

import calendar_tool as ct

ICS = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\nBEGIN:VTODO\r\nUID:u1\r\nSUMMARY:Pay rent\r\n"
       "END:VTODO\r\nEND:VCALENDAR\r\n")


class FakeCal:
    def __init__(self, multiget_ok=True, comps=("VTODO",)):
        self.multiget_ok, self.comps = multiget_ok, comps

    def search(self, **kw):
        raise RuntimeError("500 Internal Server Error")

    todos = search

    def get_supported_components(self):
        return list(self.comps)

    def children(self):
        return [("/a.ics", None, None)]

    def multiget(self, urls):
        if not self.multiget_ok:
            raise RuntimeError("500 Internal Server Error")
        cancelled = ICS.replace("END:VTODO", "STATUS:CANCELLED\r\nEND:VTODO")
        return [SimpleNamespace(data=ICS), SimpleNamespace(data=cancelled), SimpleNamespace(data=None, load=gone)]


def gone():
    raise caldav.error.NotFoundError("404")


def run(fn, *cals):
    ct.get_principal = lambda: None
    ct._get_reminder_lists = lambda principal, name=None: [("L", c) for c in cals]
    buf, code = io.StringIO(), 0
    with contextlib.redirect_stdout(buf):
        try:
            fn()
        except SystemExit as e:
            code = e.code
    return code, json.loads(buf.getvalue() or "null")


get = lambda: ct.cmd_get_reminders(SimpleNamespace(list=None, include_completed=False))

code, out = run(get, FakeCal(), FakeCal(comps=("VEVENT",)))
assert code == 0 and [r["title"] for r in out] == ["Pay rent"], (code, out)
code, out = run(get, FakeCal(), FakeCal(multiget_ok=False))
assert code == 1 and "error" in out, (code, out)
code, out = run(get, FakeCal(multiget_ok=False, comps=()))
assert code == 1 and "error" in out, (code, out)
code, out = run(lambda: ct.cmd_delete_reminder(SimpleNamespace(reminder_id="zz", list=None)), FakeCal(multiget_ok=False))
assert code == 1 and "Could not read" in out["error"], (code, out)
ct._get_reminder_lists = lambda principal, name=None: [("L", FakeCal())]
assert ct._find_todo(None, "u1") is not None
print("ok")
