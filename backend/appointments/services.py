from django.utils.dateparse import parse_datetime

from backend.residents.models import Resident
from backend.residents.services import serialize_resident

from .models import Appointment


WRITE_FIELDS = [
    "resident",
    "resident_id",
    "family_name",
    "family_phone",
    "relationship",
    "visit_time",
    "visitor_count",
    "status",
    "notes",
    "extension_reason",
    "extension_new_time",
    "extension_status",
    "extension_approved_by",
    "extension_notes",
]


def serialize_appointment(appointment):
    return {
        "id": appointment.id,
        "resident": serialize_resident(appointment.resident),
        "resident_id": appointment.resident_id,
        "family_name": appointment.family_name,
        "family_phone": appointment.family_phone,
        "relationship": appointment.relationship,
        "visit_time": appointment.visit_time.isoformat(),
        "visitor_count": appointment.visitor_count,
        "status": appointment.status,
        "notes": appointment.notes,
        "extension_reason": appointment.extension_reason,
        "extension_new_time": appointment.extension_new_time.isoformat() if appointment.extension_new_time else None,
        "extension_status": appointment.extension_status,
        "extension_approved_by": appointment.extension_approved_by,
        "extension_notes": appointment.extension_notes,
        "created_at": appointment.created_at.isoformat(),
        "updated_at": appointment.updated_at.isoformat(),
    }


def normalize_payload(payload):
    data = {field: payload.get(field) for field in WRITE_FIELDS if field in payload}
    if "resident" in data:
        data["resident_id"] = data.pop("resident")
    for key in ["visit_time", "extension_new_time"]:
        if key in data and isinstance(data[key], str) and data[key]:
            data[key] = parse_datetime(data[key])
    return data


def list_appointments(status=None):
    queryset = Appointment.objects.select_related("resident")
    if status:
        queryset = queryset.filter(status=status)
    return [serialize_appointment(item) for item in queryset]


def create_appointment(payload):
    data = normalize_payload(payload)
    Resident.objects.get(pk=data["resident_id"])
    return Appointment(**data)


def update_appointment(appointment, payload):
    data = normalize_payload(payload)
    for field, value in data.items():
        setattr(appointment, field, value)
    appointment.save()
    return appointment


def apply_extension(appointment, payload):
    if appointment.status in ["completed", "cancelled"]:
        raise ValueError("已完成或已取消的预约不能申请延期")
    if appointment.extension_status == "pending":
        raise ValueError("该预约已有待审核的延期申请")
    reason = payload.get("extension_reason", "").strip()
    new_time = payload.get("extension_new_time")
    if not reason:
        raise ValueError("请填写延期原因")
    if not new_time:
        raise ValueError("请选择新的探视时间")
    if isinstance(new_time, str):
        new_time = parse_datetime(new_time)
    appointment.extension_reason = reason
    appointment.extension_new_time = new_time
    appointment.extension_status = "pending"
    appointment.save()
    return appointment


def review_extension(appointment, payload):
    if appointment.extension_status != "pending":
        raise ValueError("该预约没有待审核的延期申请")
    action = payload.get("action")
    approved_by = payload.get("approved_by", "").strip()
    notes = payload.get("notes", "").strip()
    if action not in ["approve", "reject"]:
        raise ValueError("无效的审核操作")
    if not approved_by:
        raise ValueError("请填写审核人姓名")
    if action == "approve":
        appointment.visit_time = appointment.extension_new_time
        appointment.extension_status = "approved"
    else:
        appointment.extension_status = "rejected"
    appointment.extension_approved_by = approved_by
    appointment.extension_notes = notes
    appointment.save()
    return appointment
