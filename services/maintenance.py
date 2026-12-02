from datetime import date, timedelta

from database.db import get_connection


def schedule_status(current_odo, next_due_odo, next_due_date, warning_before_odo=500, warning_before_days=15, today=None):
    today = today or date.today()
    overdue_odo = next_due_odo is not None and current_odo >= next_due_odo
    overdue_date = bool(next_due_date) and date.fromisoformat(next_due_date[:10]) < today
    if overdue_odo or overdue_date:
        return "OVERDUE"

    due_soon_odo = next_due_odo is not None and current_odo >= max(0, next_due_odo - warning_before_odo)
    due_soon_date = False
    if next_due_date:
        due_soon_date = date.fromisoformat(next_due_date[:10]) <= today + timedelta(days=warning_before_days)
    return "DUE_SOON" if due_soon_odo or due_soon_date else "AVAILABLE"


def refresh_vehicle_maintenance_status(connection, vehicle_id):
    vehicle = connection.execute(
        "SELECT current_odo FROM vehicles WHERE id = ?", (vehicle_id,)
    ).fetchone()
    if not vehicle:
        return None

    schedules = connection.execute("""
        SELECT next_due_odo, next_due_date, warning_before_odo, warning_before_days
        FROM maintenance_schedules
        WHERE vehicle_id = ? AND is_active = 1
    """, (vehicle_id,)).fetchall()

    statuses = [
        schedule_status(
            vehicle["current_odo"], row["next_due_odo"], row["next_due_date"],
            row["warning_before_odo"], row["warning_before_days"]
        )
        for row in schedules
    ]
    status = "OVERDUE" if "OVERDUE" in statuses else (
        "DUE_SOON" if "DUE_SOON" in statuses else "AVAILABLE"
    )
    connection.execute(
        "UPDATE vehicles SET maintenance_status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (status, vehicle_id)
    )
    return status


def complete_vehicle_schedules(connection, vehicle_id, completed_on=None):
    completed_on = completed_on or date.today()
    vehicle = connection.execute(
        "SELECT current_odo FROM vehicles WHERE id = ?", (vehicle_id,)
    ).fetchone()
    if not vehicle:
        raise ValueError("Không tìm thấy phương tiện.")

    schedules = connection.execute("""
        SELECT id, interval_odo, interval_days
        FROM maintenance_schedules
        WHERE vehicle_id = ? AND is_active = 1
    """, (vehicle_id,)).fetchall()

    updated = []
    for schedule in schedules:
        next_odo = (
            vehicle["current_odo"] + schedule["interval_odo"]
            if schedule["interval_odo"] is not None else None
        )
        next_date = (
            (completed_on + timedelta(days=schedule["interval_days"])).isoformat()
            if schedule["interval_days"] is not None else None
        )
        connection.execute("""
            UPDATE maintenance_schedules
            SET next_due_odo = COALESCE(?, next_due_odo),
                next_due_date = COALESCE(?, next_due_date)
            WHERE id = ?
        """, (next_odo, next_date, schedule["id"]))
        updated.append({"schedule_id": schedule["id"], "next_due_odo": next_odo, "next_due_date": next_date})

    refresh_vehicle_maintenance_status(connection, vehicle_id)
    connection.execute(
        "UPDATE vehicles SET vehicle_status = 'AVAILABLE', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (vehicle_id,)
    )
    return updated
