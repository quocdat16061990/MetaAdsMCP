Tiêu Đề Báo Cáo

Báo Cáo Dự Án Meta Ads MCP: Tự Động Quản Lý Và Báo Cáo Chiến Dịch Quảng Cáo Facebook

Mục Đích Dự Án

Dự án này được xây dựng để kết nối Codex với tài khoản Meta/Facebook Ads thông qua MCP server. Mục tiêu là giúp người dùng kiểm tra, báo cáo và quản lý các chiến dịch quảng cáo trực tiếp bằng câu lệnh tự nhiên, thay vì phải thao tác thủ công trong Meta Ads Manager.

Hệ thống có thể dùng để:

Kiểm tra cấu hình kết nối Meta Ads.
Xem danh sách campaign quảng cáo.
Báo cáo campaign nào đang bật, campaign nào đang tắt.
Lấy dữ liệu hiệu suất quảng cáo như impressions, clicks, spend, CTR, CPC, CPM.
Xuất báo cáo ra CSV khi cần.
Tạo campaign mới ở trạng thái PAUSED để tránh phát sinh chi phí ngoài ý muốn.
Bật/tắt campaign theo ID.
Gửi báo cáo qua Telegram nếu có cấu hình bot.
Giá Trị Mang Lại

Dự án giúp rút ngắn thời gian kiểm tra quảng cáo, giảm thao tác thủ công, và cho phép báo cáo nhanh tình trạng tài khoản quảng cáo chỉ bằng prompt. Ngoài ra, skill đã được thiết kế để có thể mang qua máy khác dùng lại, tự kiểm tra file chạy, tự kiểm tra MCP registration và dùng đường dẫn tương đối để tránh lỗi dính path cũ.

Tình Trạng Hiện Tại

Dự án đã chạy được với file meta_ads_mcp.py được copy đúng ra thư mục root cùng cấp .env.example.

Kết quả test gần nhất:

Tổng campaign: 6
ACTIVE: 0
PAUSED: 6
Tất cả campaign hiện đang tắt.

Các Prompt Dùng Để Test

Kiểm tra cấu hình Meta Ads MCP giúp tôi
Báo cáo cho tôi có bao nhiêu campaign quảng cáo
Liệt kê các campaign đang ACTIVE và PAUSED
Lấy báo cáo campaign hôm qua gồm impressions, clicks, spend, ctr, cpc, cpm
Xuất báo cáo ads insights ra file CSV cho tôi
Gửi báo cáo trạng thái campaign qua Telegram
Tạo một campaign test tên "Test Campaign MCP" ở trạng thái PAUSED
Tắt tất cả campaign đang ACTIVE
Kiểm tra MCP meta-ads có đang trỏ đúng py .\meta_ads_mcp.py không
