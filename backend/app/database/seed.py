from iot_common.database.connection import SessionLocal
from iot_common.models import Room, Server


INITIAL_SERVERS = [
    {"name": "SRV-01", "size": "SMALL"},
    {"name": "SRV-02", "size": "MEDIUM"},
    {"name": "SRV-03", "size": "LARGE"},
]


def seed_database():
    with SessionLocal.begin() as session:

        room = session.get(Room, 1)

        if room is not None:
            print("Database already initialized")
            return

        room = Room(
            id=1,
            name="Data Center 01",
            incident_mode="MANUAL",
            cooling_status=True,
            power_status=True,
        )

        session.add(room)

        for config in INITIAL_SERVERS:
            server = Server(
                name=config["name"],
                size=config["size"],
                status="ON",
            )

            session.add(server)

    print("Database initialized successfully")
    print("Room created: Data Center 01")
    print("Initial servers created: 3")


if __name__ == "__main__":
    seed_database()
