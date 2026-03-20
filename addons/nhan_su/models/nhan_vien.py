from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date

class HrEmployeeInherit(models.Model):
    _inherit = 'hr.employee'
    _description = 'Kế thừa và mở rộng hr.employee'

    # Thêm các trường yêu cầu
    que_quan = fields.Char(string='Quê quán')
    so_cccd = fields.Char(string='Số CCCD', required=True, tracking=True)
    ngay_cap = fields.Date(string='Ngày cấp CCCD', tracking=True)
    noi_cap = fields.Char(string='Nơi cấp CCCD', tracking=True)

    task_count = fields.Integer(
        string='Số lượng công việc',
        compute='_compute_task_count',
        help="Số công việc nhân viên này đang phụ trách"
    )

    def _compute_task_count(self):
        for emp in self:
            emp.task_count = self.env['project.task'].search_count([
                ('employee_id', '=', emp.id)
            ])

    avg_rating = fields.Selection([
        ('0', 'Chưa có'),
        ('1', '1 sao'),
        ('2', '2 sao'),
        ('3', '3 sao'),
        ('4', '4 sao'),
        ('5', '5 sao'),
    ], string='Đánh giá trung bình', compute='_compute_avg_rating', help="Điểm đánh giá trung bình từ các Task đã hoàn thành")

    def _compute_avg_rating(self):
        for emp in self:
            # Lấy tất cả task của nhân viên này mà đã có đánh giá (>0)
            tasks = self.env['project.task'].search([
                ('employee_id', '=', emp.id),
                ('rating', '!=', '0')
            ])
            if tasks:
                total_score = sum(int(t.rating) for t in tasks)
                # Tính trung bình và làm tròn
                avg = total_score / len(tasks)
                emp.avg_rating = str(round(avg))
            else:
                emp.avg_rating = '0'
            
            # Tính toán cho field Float để vẽ biểu đồ
            try:
                emp.kpi_score = float(emp.avg_rating)
            except:
                emp.kpi_score = 0.0

    # Field số thực để dùng cho Graph View, lưu vào DB và Group theo Average
    kpi_score = fields.Float(string='Điểm KPI (Số)', compute='_compute_avg_rating', store=True, group_operator="avg")



    def action_view_employee_tasks(self):
        self.ensure_one()
        return {
            'name': 'Công việc của ' + self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'view_mode': 'tree,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id},
        }

    # Ràng buộc kiểm tra tuổi và CCCD
    _sql_constraints = [
        ('so_cccd_unique', 'UNIQUE(so_cccd)', 'Số CCCD đã tồn tại trong hệ thống!')
    ]

    @api.constrains('so_cccd')
    def _check_cccd_format(self):
        for rec in self:
            if rec.so_cccd:
                if not rec.so_cccd.isdigit():
                     raise ValidationError("Số CCCD phải hoàn toàn là ký tự số!")
                if len(rec.so_cccd) not in (9, 12):
                    raise ValidationError("Số CCCD phải có độ dài chuẩn là 9 hoặc 12 số!")

    @api.constrains('birthday')
    def _check_birthday(self):
        for rec in self:
            if rec.birthday and rec.birthday > fields.Date.today():
                raise ValidationError("Ngày sinh không được lớn hơn ngày hiện tại!")
            
            if rec.birthday:
                age = (date.today() - rec.birthday).days // 365
                if age < 18:
                    raise ValidationError("Nhân viên phải đủ 18 tuổi!")
