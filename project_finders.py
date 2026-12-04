from dataclasses import dataclass

from finders import PatternFinder, SpecVersionFinder, SubRepoFinder

PatternFinderType = list[PatternFinder | SubRepoFinder]


@dataclass
class Finders:
    # The finder(s) to use to get supported spec versions.
    #
    # Leave empty if no spec versions were ever implemented.
    spec_version_finders: PatternFinderType | None

    # The finder(s) to use to get supported room versions.
    #
    # Leave empty if no room versions were ever implemented.
    room_version_finders: PatternFinderType | None

    # The finder(s) to use to get the default room version.
    #
    # Leave empty if no default room version was ever implemented.
    default_room_version_finders: PatternFinderType | None


class ConduitFinders(Finders):
    """Base finders for Conduit=based projects."""

    @staticmethod
    def get_spec_version_finders(extra_paths: list[str]) -> PatternFinderType | None:
        return [
            SpecVersionFinder(
                paths=[
                    "src/client_server.rs",
                    "src/main.rs",
                    "src/client_server/unversioned.rs",
                    "src/api/client_server/unversioned.rs",
                ]
                + extra_paths,
            )
        ]

    spec_version_finders = get_spec_version_finders(
        ["conduit/src/api/client_server/unversioned.rs"]
    )

    @staticmethod
    def get_room_version_finders(extra_paths: list[str]) -> PatternFinderType:
        return [
            PatternFinder(
                paths=[
                    "src/client_server.rs",
                    "src/client_server/capabilities.rs",
                    "src/database/globals.rs",
                    "src/server_server.rs",
                    "src/service/globals/mod.rs",
                ]
                + extra_paths,
                pattern=r'"(\d+)".to_owned\(\)|RoomVersionId::V(?:ersion)?(\d+)(?:,|])',
            ),
        ]

    room_version_finders = get_room_version_finders(
        ["conduit/src/service/globals/mod.rs"]
    )

    @staticmethod
    def get_default_room_version_finders(
        extra_paths: list[str], additional_pattern: str = r""
    ) -> PatternFinderType | None:
        return [
            PatternFinder(
                paths=[
                    "src/client_server.rs",
                    "src/client_server/capabilities.rs",
                    "src/database/globals.rs",
                    "src/server_server.rs",
                    "src/config/mod.rs",
                ]
                + extra_paths,
                pattern=r'default: "(\d+)"|default: RoomVersionId::V(?:ersion)?(\d+),|default_room_version = RoomVersionId::V(?:ersion)?(\d+);|^ +RoomVersionId::V(?:ersion)?(\d+)$'
                + additional_pattern,
            ),
        ]

    default_room_version_finders = get_default_room_version_finders(
        ["conduit/src/config/mod.rs", "conduit-config/src/lib.rs"]
    )


class ConduwuitFinders(ConduitFinders):
    spec_version_finders = ConduitFinders.get_spec_version_finders(
        ["src/api/client/unversioned.rs"]
    )
    room_version_finders = ConduitFinders.get_room_version_finders(
        ["src/core/info/room_version.rs"]
    )
    default_room_version_finders = ConduitFinders.get_default_room_version_finders(
        ["src/core/config/mod.rs"],
        r"|default_default_room_version.+RoomVersionId::V(\d+)",
    )


class ContinuwuityFinders(ConduwuitFinders):
    spec_version_finders = ConduitFinders.get_spec_version_finders(
        ["src/api/client/unversioned.rs", "src/core/matrix/versions.rs"]
    )


class TuwunelFinders(ConduitFinders):
    spec_version_finders = ConduitFinders.get_spec_version_finders(
        ["src/api/client/unversioned.rs", "src/api/client/versions.rs"]
    )
    room_version_finders = ConduitFinders.get_room_version_finders(
        ["src/core/info/room_version.rs", "src/core/config/room_version.rs"]
    )
    default_room_version_finders = ConduitFinders.get_default_room_version_finders(
        ["src/core/config/mod.rs", "src/core/config/rooms.rs"],
        r"|default_default_room_version.+RoomVersionId::V(\d+)|default_default_version.+RoomVersionId::V(\d+)",
    )


class DendriteFinders(Finders):
    """Base finders for Dendrite-based projects."""

    spec_version_finders = [  # noqa: RUF012
        SpecVersionFinder(
            paths=[
                "src/github.com/matrix-org/dendrite/clientapi/routing/routing.go",
                "clientapi/routing/routing.go",
            ],
            # Dendrite declares a v1.0, which never existed.
            to_ignore=["v1.0"],
        )
    ]
    room_version_finders = [  # noqa: RUF012
        # gomatrixserverlib was vendored early in the project, but before room versions were a thing.
        PatternFinder(
            paths=["roomserver/version/version.go"],
            pattern=r"RoomVersionV(\d+)",
        ),
        SubRepoFinder(
            repository="https://github.com/matrix-org/gomatrixserverlib",
            commit_finder=PatternFinder(
                paths=["go.mod"],
                pattern=r"github.com/matrix-org/gomatrixserverlib v0\.0\.0-\d+-([0-9a-f]+)",
            ),
            finder=PatternFinder(
                paths=["eventversion.go"], pattern=r"RoomVersionV(\d+)"
            ),
        ),
    ]
    default_room_version_finders = [  # noqa: RUF012
        PatternFinder(
            paths=[
                "roomserver/version/version.go",
                "setup/config/config_roomserver.go",
            ],
            pattern=r"return gomatrixserverlib.RoomVersionV(\d+)|DefaultRoomVersion = gomatrixserverlib.RoomVersionV(\d+)",
            # Dendrite declared room version 2 as a default, but that was invalid.
            to_ignore=["2"],
        ),
    ]


class ZendriteFinders(DendriteFinders):
    room_version_finders = (DendriteFinders.room_version_finders or []) + [
        # For a period github.com/jackmaninov/gomatrixserverlib was used to replace github.com/matrix-org/gomatrixserverlib
        # but this didn't have any impact on supported versions.
        SubRepoFinder(
            repository="https://codefloe.com/pat-s/gomatrixserverlib",
            commit_finder=PatternFinder(
                paths=["go.mod"],
                # The versions are of the form v0.0.0-<commit> OR vX.Y.Z OR vX.Y.Z-0.YYYYMMDDHHmmSS-<commit>.
                # The latter format doesn't always use real tags, so we need the commit instead, try to match that
                # first.
                pattern=r"codefloe.com/pat-s/gomatrixserverlib (?:v\d\.\d\.\d-[\.\d]+-([0-9a-f]+)|(v[1-9]\.\d.\d))",
                to_ignore=["v1.2.3"],
            ),
            finder=PatternFinder(
                paths=["eventversion.go"], pattern=r"RoomVersionV(\d+)"
            ),
        ),
    ]


class SynapseLegacyFinders(Finders):
    """Base finders for Synapse legacy-based projects."""

    @staticmethod
    def get_spec_version_finders(base_path: str) -> PatternFinderType | None:
        return [SpecVersionFinder(paths=[f"{base_path}/rest/client/versions.py"])]

    spec_version_finders = get_spec_version_finders("synapse")

    @staticmethod
    def get_room_version_finders(base_path: str) -> PatternFinderType | None:
        return [
            PatternFinder(
                paths=[
                    f"{base_path}/api/constants.py",
                    f"{base_path}/api/room_versions.py",
                ],
                pattern=r"RoomVersions.V(\d+)",
            ),
        ]

    room_version_finders = get_room_version_finders("synapse")

    @staticmethod
    def get_default_room_version_finders(base_path: str) -> PatternFinderType | None:
        return [
            PatternFinder(
                paths=[
                    f"{base_path}/api/constants.py",
                    f"{base_path}/api/room_versions.py",
                    f"{base_path}/config/server.py",
                ],
                pattern=r'(?:DEFAULT_ROOM_VERSION = RoomVersions.V|DEFAULT_ROOM_VERSION = "|"default_room_version", ")(\d+)',
            ),
        ]

    default_room_version_finders = get_default_room_version_finders("synapse")


class SynapseFinders(SynapseLegacyFinders):
    """Base finders for Synapse-based projects."""

    assert SynapseLegacyFinders.spec_version_finders is not None
    spec_version_finders = SynapseLegacyFinders.spec_version_finders + [
        SpecVersionFinder(paths=["rust/src/handlers/versions.rs"])
    ]

    assert SynapseLegacyFinders.room_version_finders is not None
    room_version_finders = SynapseLegacyFinders.room_version_finders + [
        PatternFinder(
            paths=["rust/src/room_versions.rs"],
            pattern=r"ROOM_VERSION_V(\d+)|const V(\d+): RoomVersion",
        ),
    ]


class MaelstromFinders(Finders):
    """Base finders for Maelstrom-based projects."""

    spec_version_finders = [  # noqa: RUF012
        SpecVersionFinder(
            paths=[
                "src/server/handlers/admin.rs",
                "crates/maelstrom-api/src/handlers/versions.rs",
            ]
        ),
    ]
    room_version_finders = [  # noqa: RUF012
        PatternFinder(
            paths=["crates/maelstrom-api/src/handlers/capabilities.rs"],
            pattern=r'"(\d+)"',
        )
    ]
    default_room_version_finders = [  # noqa: RUF012
        PatternFinder(
            paths=["crates/maelstrom-api/src/handlers/capabilities.rs"],
            pattern=r'"default": "(\d+)"',
        )
    ]
