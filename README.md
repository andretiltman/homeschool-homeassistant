# HomeSchool for Home Assistant

Each kid's [HomeSchool](https://github.com/andretiltman) points and today's tasks in Home Assistant.

For every person in the family, kids and parents, a device with:

| Entity | What it shows |
|---|---|
| `sensor.<name>_points` | Points balance, with `level`, `streak`, `total_earned`, `next_level_at` and `role` |
| `sensor.<name>_tasks_left_today` | Tasks not yet ticked, with `total`, `waiting_for_parent` and `approved` |
| `todo.<name>_tasks` | Their own tasks today |
| `calendar.<name>_school` | Their planned lessons from HomeSchool's timetable |

And a **Family** device with `todo.family_tasks`: today's shared jobs (feed the dogs, take out the trash). Anyone can tick one; the first tick stands for everyone and the points go to whoever ticked it.

Ticking a task (a dashboard, the HA app, or Assist) sends it to HomeSchool: a kid's tick waits for a parent to approve it, a parent's is approved at once. Unticking is refused: a parent undoes it in HomeSchool. Tasks and points refresh every minute, the calendars every 15 minutes.

**Who is who:** a tick on the family list goes to the Home Assistant user who made it. The integration matches HA users to HomeSchool people by first name; to set it yourself, open the integration's **Configure**.

## Install

**With HACS:** HACS → ⋮ → Custom repositories → add this repository as an *Integration*, then download **HomeSchool** and restart Home Assistant.

**By hand:** copy `custom_components/homeschool` into your Home Assistant `config/custom_components/` folder (Samba, the File editor or SSH add-on), then restart Home Assistant.

Then **Settings → Devices & services → Add integration → HomeSchool**, and enter:

- **Address**: HomeSchool's URL, e.g. `https://school.example.org`
- **Integration key**: `INTEGRATION_API_KEY` from HomeSchool's `.env` (HomeSchool also needs `FAMILY_REFERENCE` set)

If you used HomeSchool's own `HA_URL`/`HA_TOKEN` push sensors before, remove those two settings from HomeSchool's `.env`; this integration replaces them.

## Development

```bash
uv venv .venv && uv pip install --python .venv pytest-homeassistant-custom-component
.venv/bin/python -m pytest
```
