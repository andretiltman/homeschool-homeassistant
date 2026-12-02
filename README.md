# HomeSchool for Home Assistant

Each kid's [HomeSchool](https://github.com/andretiltman) points and today's tasks in Home Assistant.

For every kid, a device with:

| Entity | What it shows |
|---|---|
| `sensor.<kid>_points` | Points balance, with `level`, `streak`, `total_earned` and `next_level_at` |
| `sensor.<kid>_tasks_left_today` | Tasks not yet ticked, with `total`, `waiting_for_parent` and `approved` |
| `todo.<kid>_tasks` | Today's tasks as a to-do list |

Ticking a task in the to-do list (a dashboard, the HA app, or Assist) sends it to HomeSchool, where it waits for a parent to approve it like a tick from the HomeSchool app. Unticking is refused: a parent undoes it in HomeSchool. Data refreshes every minute.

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
