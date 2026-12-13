# GearS — Helpdesk AI Agent

## Giới thiệu doanh nghiệp
**GearS** (doanh nghiệp hư cấu) là hệ thống bán lẻ thiết bị Gaming Gear và phụ kiện công nghệ (chuột gaming, bàn phím cơ, tai nghe, tay cầm chơi game, cáp/sạc). Hệ thống Helpdesk Agent hỗ trợ tự động phân loại yêu cầu, tra cứu thông tin đơn hàng/tồn kho, giải đáp chính sách bảo hành và tạo phiếu hỗ trợ cho khách hàng.

## 5 loại yêu cầu khách hàng thường gửi
1. **Tra cứu trạng thái đơn hàng (`check_order`):** Khách cung cấp mã đơn hàng (định dạng `GS-xxxx`) hoặc số điện thoại để kiểm tra tiến độ giao hàng và thời gian dự kiến nhận.
2. **Kiểm tra tồn kho & phiên bản sản phẩm (`check_stock`):** Khách hỏi một mẫu chuột, bàn phím hoặc tai nghe cụ thể còn hàng hay không, còn đúng màu sắc hoặc loại switch mong muốn không.
3. **Yêu cầu đổi trả / hoàn tiền (`return_refund`):** Khách phản ánh sản phẩm gặp lỗi kỹ thuật (double-click, liệt phím, hỏng mic) hoặc giao sai mẫu và yêu cầu đổi mới 1-1 hoặc hoàn tiền.
4. **Hỏi chính sách bảo hành & vận chuyển (`policy_inquiry`):** Khách hỏi thời hạn đổi trả miễn phí, điều kiện bảo hành chính hãng, phí vận chuyển hoặc ưu đãi thành viên.
5. **Khiếu nại / Tạo ticket & Ngoài phạm vi (`support_ticket` / `out_of_scope`):** Khách báo giao thiếu phụ kiện, cần đổi địa chỉ giao gấp phải chuyển nhân viên xử lý, hoặc hỏi dịch vụ cửa hàng không cung cấp (như sửa chữa phần cứng laptop, điện thoại).