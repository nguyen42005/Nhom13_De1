from odoo import models, fields, api
from datetime import timedelta

class ProjectTaskInherit(models.Model):
    _inherit = 'project.task'
    _description = 'Kế thừa Project Task để liên kết nhân sự và CRM'

    # Liên kết với Nhân viên (hr.employee) thay vì User
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên thực hiện',
        tracking=True,
        help="Nhân viên chịu trách nhiệm thực hiện công việc này"
    )

    # Thông tin liên hệ khách hàng (Lấy từ partner_id)
    partner_phone = fields.Char(
        string='SĐT Khách hàng',
        related='partner_id.phone',
        readonly=True
    )
    partner_email = fields.Char(
        string='Email Khách hàng',
        related='partner_id.email',
        readonly=True
    )

    rating = fields.Selection([
        ('0', 'Chưa đánh giá'),
        ('1', 'Tệ ⭐️'),
        ('2', 'Trung bình ⭐️⭐️'),
        ('3', 'Khá ⭐️⭐️⭐️'),
        ('4', 'Tốt ⭐️⭐️⭐️⭐️'),
        ('5', 'Xuất sắc ⭐️⭐️⭐️⭐️⭐️'),
    ], string='Đánh giá chất lượng', default='0', tracking=True)

    is_near_deadline = fields.Boolean(string='Sắp đến hạn', compute='_compute_is_near_deadline')

    @api.depends('date_deadline')
    def _compute_is_near_deadline(self):
        for task in self:
            if task.date_deadline:
                # Nếu deadline <= hôm nay + 2 ngày VÀ chưa quá hạn
                near_date = fields.Date.today() + timedelta(days=2)
                task.is_near_deadline = fields.Date.today() <= task.date_deadline <= near_date
                task.is_near_deadline = False

    @api.model
    def create(self, vals):
        # 1. Tạo Task bình thường
        task = super(ProjectTaskInherit, self).create(vals)
        
        # 2. Tự động gửi Email nếu có Nhân viên phụ trách
        if task.employee_id and task.employee_id.work_email:
            try:
                # Lấy template
                template = self.env.ref('nhan_su.email_template_new_task_assigned')
                # Gửi email ngay lập tức (force_send=True)
                template.send_mail(task.id, force_send=True)
            except Exception as e:
                # Nếu lỗi gửi mail thì cũng không chặn việc tạo Task
                pass
        
        return task

    @api.onchange('partner_id')
    def _onchange_partner_id_auto_info(self):
        """Tự động điền thông tin khách hàng vào mô tả khi chọn khách"""
        if self.partner_id:
            info = []
            info.append(f"Khách hàng: {self.partner_id.name}")
            if self.partner_id.phone:
                info.append(f"Điện thoại: {self.partner_id.phone}")
            if self.partner_id.email:
                info.append(f"Email: {self.partner_id.email}")
            if self.partner_id.street:
                info.append(f"Địa chỉ: {self.partner_id.street}")
            
            contact_str = "\n".join(info)
            
            # Giữ lại mô tả cũ nếu có
            current_desc = self.description or ""
            if contact_str not in current_desc:
                self.description = f"{contact_str}\n\n--- Yêu cầu chi tiết ---\n{current_desc}"

    @api.onchange('employee_id')
    def _onchange_employee_id_sync_user(self):
        """Tự động thêm User của nhân viên vào danh sách người thực hiện"""
        if self.employee_id and self.employee_id.user_id:
            # Thêm user_id của nhân viên đó vào field user_ids (Many2many)
            # (4, id) là cú pháp đặc biệt của Odoo để thêm 1 bản ghi vào quan hệ
            if self.employee_id.user_id not in self.user_ids:
                self.user_ids = [(4, self.employee_id.user_id.id)]
