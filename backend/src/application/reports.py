"""Composição da exclusão de relatos sem dependência circular entre módulos."""

from src.modules.comments.public import delete_for_report


async def delete_report(service, report_id, *, author_id):
    await service.delete(
        report_id, author_id=author_id, delete_comments=delete_for_report
    )
