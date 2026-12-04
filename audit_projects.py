import json
from datetime import datetime, timedelta, timezone

from data import Maturity
from projects import load_projects

TWO_YEARS_AGO = datetime.now(timezone.utc) - timedelta(weeks=52 * 2)


def find_missing_finder_projects():
    """
    Reads project data and compares it against finder configurations defined in projects.py.
    """
    with open("data.json", "r") as f:
        data = json.load(f)
    if not data:
        return

    last_commit_by_project = {
        name: datetime.fromisoformat(project["last_commit_date"])
        for name, project in data["homeserver_versions"].items()
    }

    for project in load_projects():
        # Skip projects which are old or unstarted.
        if (
            last_commit_by_project[project.name.lower()] < TWO_YEARS_AGO
            or project.maturity == Maturity.Unstarted
        ):
            continue

        # Skip projects with all data.
        if (
            project.spec_version_finders
            and project.room_version_finders
            and project.default_room_version_finders
        ):
            continue

        print(f"{project.name} missing:")
        for prop in [
            "spec_version_finders",
            "room_version_finders",
            "default_room_version_finders",
        ]:
            if not getattr(project, prop):
                print(f"\t{prop}")


if __name__ == "__main__":
    find_missing_finder_projects()
