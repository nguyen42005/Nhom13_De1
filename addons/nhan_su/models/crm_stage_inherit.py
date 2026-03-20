from odoo import models, fields

class CrmStageInherit(models.Model):
    _inherit = 'crm.stage'

    auto_create_task = fields.Boolean(
        string="Tự động tạo Task",
        help="Khi cơ hội được kéo vào giai đoạn này, hệ thống sẽ tự động tạo một công việc bên Project."
    )
