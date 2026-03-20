from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)

class CrmLeadInherit(models.Model):
    _inherit = 'crm.lead'

    # Thêm trường chọn Nhân viên (thay vì User)
    employee_id = fields.Many2one('hr.employee', string='Nhân viên phụ trách')

    def write(self, vals):
        _logger.info("CRM LEAD WRITE CALLED with vals: %s", vals)
        # Gọi hàm write của lớp cha trước để lưu dữ liệu
        res = super(CrmLeadInherit, self).write(vals)
        
        # Logic tự động tạo Task khi WON
        if 'stage_id' in vals:
            # Lấy stage mới
            new_stage = self.env['crm.stage'].browse(vals['stage_id'])
            _logger.info("New Stage: %s, Auto Task: %s, Is Won: %s", new_stage.name, new_stage.auto_create_task, new_stage.is_won)
            
            # Kiểm tra nếu Stage mới có bật "Tự động tạo Task" HOẶC là Won
            if new_stage.auto_create_task or new_stage.is_won:
                _logger.info("TRIGGERING AUTO TASK CREATION")
                for lead in self:
                    # Chỉ tạo task nếu chưa có task nào liên kết (tránh tạo trùng khi bấm sửa đi sửa lại)
                    # Ở đây ta check đơn giản bằng cách tìm xem có task nào tên giống lead này không
                    # Hoặc tốt hơn: Thêm 1 field Many2one 'task_id' vào crm.lead để link. 
                    # Nhưng để đơn giản cho bài tập, ta cứ tạo luôn.
                    
                    # TẠO DỰ ÁN MỚI (Mỗi Deal là 1 Dự án)
                    new_project = self.env['project.project'].create({
                        'name': lead.name, # Tên dự án = Tên Deal
                        'partner_id': lead.partner_id.id if lead.partner_id else False,
                        'user_id': lead.user_id.id if lead.user_id else False, # Quản trị dự án = Sales
                    })

                    # Tự động thêm các cột (Stage) cơ bản cho dự án
                    stage_names = ['Mới', 'Đang thực hiện', 'Hoàn thành']
                    for name in stage_names:
                        # Tìm xem stage GLOBAL (không thuộc user nào) đã có chưa
                        stage = self.env['project.task.type'].search([
                            ('name', '=ilike', name),
                            ('user_id', '=', False) 
                        ], limit=1)
                        
                        if not stage:
                            # Nếu chưa có, tạo mới và đảm bảo là Global (user_id=False)
                            stage = self.env['project.task.type'].create({
                                'name': name,
                                'user_id': False
                            })
                        
                        # Gán stage vào dự án mới
                        stage.write({'project_ids': [(4, new_project.id)]})

                    from datetime import timedelta # Import thư viện thời gian
                    
                    # Logic xác định Deadline thông minh
                    # 1. Nếu Sales đã chốt ngày bên CRM (date_deadline) -> Dùng ngày đó.
                    # 2. Nếu không -> Mặc định +7 ngày.
                    task_deadline = lead.date_deadline if lead.date_deadline else (fields.Date.today() + timedelta(days=7))

                    # Tạo Task khởi tạo trong Dự án mới đó
                    task_vals = {
                        'name': "Công việc khởi tạo",
                        'project_id': new_project.id, 
                        'partner_id': lead.partner_id.id if lead.partner_id else False,
                        'description': (lead.description or "") + f"\n\n--- Thông tin Deal ---\nDoanh thu dự kiến: {lead.expected_revenue}",
                        'date_deadline': task_deadline,
                        # Gán Nhân viên thi công (lấy từ CRM)
                        'employee_id': lead.employee_id.id if lead.employee_id else False
                    }

                    # Nếu nhân viên đó có tài khoản User -> Gán luôn vào user_ids để họ thấy task
                    # (Logic: lead.employee_id.user_id)
                    assigned_users = []
                    if lead.employee_id and lead.employee_id.user_id:
                        assigned_users.append(lead.employee_id.user_id.id)
                    elif lead.user_id: # Nếu không chọn nhân viên, thì gán cho Sales
                         assigned_users.append(lead.user_id.id)
                    
                    if assigned_users:
                        task_vals['user_ids'] = [(6, 0, assigned_users)]

                    self.env['project.task'].create(task_vals)
        
        return res
