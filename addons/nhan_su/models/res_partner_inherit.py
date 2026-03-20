from odoo import models, fields, api

class ResPartnerInherit(models.Model):
    _inherit = 'res.partner'
    _description = 'Kế thừa res.partner để liên kết với Task'

    task_count = fields.Integer(
        string='Số công việc',
        compute='_compute_task_count',
        help="Số lượng công việc liên quan đến khách hàng này"
    )

    vip_rank = fields.Selection([
        ('bronze', 'Đồng 🥉'),
        ('silver', 'Bạc 🥈'),
        ('gold', 'Vàng 🥇')
    ], string='Hạng thành viên', compute='_compute_vip_rank', store=False, default='bronze')

    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên phụ trách',
        help="Nhân viên chịu trách nhiệm chính với khách hàng này",
        tracking=True
    )

    @api.depends('task_count')
    def _compute_vip_rank(self):
        for partner in self:
            # Logic phân hạng dựa trên số lượng Task
            # < 2: Đồng
            # 2 - 4: Bạc
            # >= 5: Vàng
            if partner.task_count >= 5:
                partner.vip_rank = 'gold'
            elif partner.task_count >= 2:
                partner.vip_rank = 'silver'
            else:
                partner.vip_rank = 'bronze'

    def _compute_task_count(self):
        for partner in self:
            # Đếm số task mà partner_id là khách hàng này
            partner.task_count = self.env['project.task'].search_count([
                ('partner_id', '=', partner.id)
            ])

    def action_view_tasks(self):
        self.ensure_one()
        return {
            'name': 'Công việc của ' + self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'view_mode': 'tree,form',
            'domain': [('partner_id', '=', self.id)],
            'context': {'default_partner_id': self.id}, # Tự động điền khách hàng khi tạo mới từ đây
        }
