"""Nội dung phiên bản 1 của Mẫu 1–4, 6–9, chuyển từ các mẫu Word NXB đang dùng.

Các tên ví dụ trong mẫu gốc được thay bằng ô điền. Số CCCD/CMND để dòng chấm cho người ký ghi tay
(Portal không lưu số CCCD). BTV sửa tiếp trên Portal khi quy định thay đổi.
"""

CCCD_LINE = "Số CCCD/CMND: ……………………  Cấp ngày: ……………………  Nơi cấp: ……………………"

NXB_HEADER = "ĐẠI HỌC KINH TẾ TP. HỒ CHÍ MINH\nNHÀ XUẤT BẢN KINH TẾ TP. HỒ CHÍ MINH"
PLACE_DATE = "TP. Hồ Chí Minh, {{ngay_lap}}"

SEED: dict[str, dict[str, str]] = {
    "FORM_1": {
        "header_left": "{{uq_co_quan|Bên ủy quyền – Cơ quan (ghi trên đầu văn bản)}}\n"
        "{{tac_gia_chinh_don_vi}}",
        "place_date": PLACE_DATE,
        "title": "GIẤY ỦY QUYỀN",
        "body": """## I. Bên ủy quyền:
1. Đơn vị công tác: {{tac_gia_chinh_don_vi}}
2. Họ và tên: {{tac_gia_chinh}}
3. Chức vụ: {{tac_gia_chinh_chuc_vu}}
4. """
        + CCCD_LINE
        + """
## II. Bên được ủy quyền:
1. Đơn vị công tác: {{duq_don_vi|Bên được ủy quyền – Đơn vị công tác}}
2. Họ và tên: {{duq_ho_ten|Bên được ủy quyền – Họ và tên}}
3. Chức vụ: {{duq_chuc_vu|Bên được ủy quyền – Chức vụ}}
4. """
        + CCCD_LINE
        + """
## III. Nội dung ủy quyền:
Tôi {{tac_gia_chinh}}, {{tac_gia_chinh_chuc_vu}} – {{tac_gia_chinh_don_vi}} đồng ý ủy quyền cho {{duq_don_vi}} do ông/bà {{duq_ho_ten}} làm {{duq_chuc_vu}} được đứng tên liên kết xuất bản tác phẩm “{{ten_tac_pham}}” với Nhà xuất bản Kinh tế TP. Hồ Chí Minh.""",
        "signatures": """NGƯỜI ĐƯỢC ỦY QUYỀN
_(Ký, ghi rõ họ tên)_
[ký]
{{duq_ho_ten}}
---
NGƯỜI ỦY QUYỀN
_(Ký, ghi rõ họ tên)_
[ký]
{{tac_gia_chinh}}""",
    },
    "FORM_2": {
        "header_left": "",
        "place_date": "",
        "title": "GIẤY CHẤP THUẬN\nSử dụng tác phẩm, tài liệu để xuất bản, tái bản",
        "body": """- Họ và tên tác giả/chủ sở hữu quyền tác giả: {{tac_gia_chinh}}
- Số CCCD: ……………………  cấp ngày ……………………  tại ……………………
- Địa chỉ: {{tac_gia_chinh_dia_chi}}
Với tư cách là tác giả, chủ sở hữu quyền tác giả, tôi (chúng tôi) đồng ý:
- Tổ chức/cá nhân: Nhà xuất bản Kinh tế TP. HCM
- Số quyết định thành lập: 444/GP-BTTTT ngày 08 tháng 9 năm 2015
- Địa chỉ: 279 Nguyễn Tri Phương, Phường Diên Hồng, TP. HCM
- Email: nxbkt@ueh.edu.vn
Được xuất bản tác phẩm, tài liệu (tái bản xuất bản phẩm) sau đây:
- Tên tác phẩm, tài liệu, xuất bản phẩm: **{{ten_tac_pham}}**
- Số giấy chứng nhận đăng ký quyền tác giả (nếu có): {{so_gcn_quyen_tac_gia|Số giấy chứng nhận đăng ký quyền tác giả, ngày cấp (nếu có)}}
- Số trang bản thảo (bản mẫu): {{so_trang}} trang.  Khổ giấy/Định dạng: {{kho_sach}}
- Họ và tên tác giả: {{tac_gia}}
- Ngôn ngữ xuất bản: {{ngon_ngu}} – Phương thức xuất bản (in, điện tử): {{phuong_thuc_xuat_ban}}
- Số lượng bản in: {{so_luong_in}} cuốn – Phương tiện điện tử hoặc website đăng tải: {{xb_dien_tu}}
- Thời gian thực hiện xuất bản (tái bản): {{thoi_gian_xuat_ban|Thời gian thực hiện xuất bản (từ ngày … đến ngày … hoặc không hạn chế)}}
- Số lần xuất bản, tái bản: {{lan_xuat_ban}}
- Số tập: {{so_tap|Số tập}}
Bằng văn bản này, tôi cam đoan những điều sau:
Tác phẩm, tài liệu, xuất bản phẩm “{{ten_tac_pham}}” là do tôi (nhóm chúng tôi) biên soạn. Các phần trong nội dung này không sao chép bất kỳ cuốn sách hoặc công trình khoa học của các tác giả nào khác. Tôi chịu trách nhiệm trước pháp luật căn cứ Luật Xuất bản và Luật Sở hữu trí tuệ.
Đề nghị Nhà xuất bản Kinh tế TP. HCM tuân thủ đúng quy định pháp luật về xuất bản, sở hữu trí tuệ và nội dung của Giấy chấp thuận này./.""",
        "signatures": """_TP. Hồ Chí Minh, {{ngay_lap}}_
TÁC GIẢ/CHỦ SỞ HỮU QUYỀN TÁC GIẢ
HOẶC NGƯỜI ĐƯỢC ỦY QUYỀN
_(Ký tên, ghi rõ họ tên và đóng dấu nếu là tổ chức)_
[ký]
{{tac_gia_chinh}}""",
    },
    "FORM_3": {
        "header_left": "",
        "place_date": PLACE_DATE,
        "title": "ĐƠN ĐỀ NGHỊ",
        "body": """# Kính gửi: Nhà xuất bản Kinh tế TP. Hồ Chí Minh
- Tên đơn vị, cá nhân xin cấp QĐXB: {{don_vi_de_nghi}}
- Người đại diện: {{nguoi_dai_dien}}  Chức vụ: {{nguoi_dai_dien_chuc_vu}}
- """
        + CCCD_LINE
        + """
- Điện thoại: {{nguoi_dai_dien_dien_thoai}}
- Địa chỉ liên hệ: {{nguoi_dai_dien_dia_chi}}
Đề nghị Nhà xuất bản Kinh tế TP. Hồ Chí Minh cấp QĐXB cho ấn phẩm sau:
| STT | Tên sách | Số trang | Khổ sách | Thể loại | Số lượng in |
| 1 | **{{ten_tac_pham}}**<br>Tác giả: {{tac_gia}}<br>Ngôn ngữ xuất bản: {{ngon_ngu}}<br>Tóm tắt nội dung: {{tom_tat}} | {{so_trang}} | {{kho_sach}} | {{the_loai}} | {{so_luong_in}} cuốn |
- Lần xuất bản: {{lan_xuat_ban}}
- Thông tin nhà in (tên, địa chỉ): {{nha_in|Nhà in (tên, địa chỉ)}}
- Bản quyền: {{ban_quyen|Bản quyền thuộc về}}
Trân trọng.""",
        "signatures": """NGƯỜI ĐỀ NGHỊ
_(Ký, ghi rõ họ tên)_
[ký]
{{nguoi_dai_dien}}""",
    },
    "FORM_4": {
        "header_left": NXB_HEADER + "\nSố: {{so_phieu_duyet|Số phiếu duyệt}}/DBT-ĐHKT-NXB",
        "place_date": PLACE_DATE,
        "title": "PHIẾU DUYỆT BẢN THẢO",
        "body": """Tên bản thảo: **{{ten_tac_pham}}**
Tác giả: {{tac_gia}}
Số lượng trang (hoặc dung lượng bản thảo điện tử): {{so_trang}}
Khuôn khổ (hoặc định dạng số bản thảo điện tử): {{kho_sach}}
Lần xuất bản: {{lan_xuat_ban}}
Họ tên biên tập viên của nhà xuất bản: {{bien_tap_vien}} – Lần biên tập: {{lan_bien_tap|Lần biên tập}}
Dự kiến số lượng in: {{so_luong_in}} – Dự kiến in tại: {{nha_in|Nhà in (tên, địa chỉ)}}
Dự kiến đăng tải trên website hoặc phương tiện điện tử: {{xb_dien_tu}}
Tên đối tác liên kết (nếu có): {{doi_tac_lien_ket}}
Số hợp đồng liên kết: {{so_hop_dong}} ngày {{ngay_hop_dong}}
Tên biên tập viên của đối tác liên kết (nếu liên kết biên tập sơ bộ): {{btv_doi_tac|Biên tập viên của đối tác liên kết (nếu có)}}
## 1. Ý kiến Biên tập viên nhà xuất bản
- Tóm tắt nội dung bản thảo: {{tom_tat}}
- Ý kiến đề xuất (đồng ý biên tập hoặc từ chối biên tập và lý do): {{y_kien_btv|Ý kiến đề xuất của Biên tập viên|dai}}
_Ký và ghi rõ họ tên_
[ký]
## 2. Ý kiến Trưởng ban biên tập (nếu có)
- Ý kiến đề xuất (đồng ý hoặc ý kiến khác): {{y_kien_truong_ban|Ý kiến Trưởng ban biên tập|dai}}
_Ký và ghi rõ họ tên_
[ký]
## 3. Ý kiến Tổng biên tập
- Ý kiến đề xuất (đồng ý hoặc ý kiến khác): {{y_kien_tong_bien_tap|Ý kiến Tổng biên tập|dai}}
_Ký và ghi rõ họ tên_
[ký]
## 4. Ý kiến của Giám đốc (Tổng giám đốc)
Đồng ý hoặc ý kiến khác: {{y_kien_giam_doc|Ý kiến của Giám đốc}}
## 5. Phiếu này được lập thành 02 bản, 01 bản lưu tại nhà xuất bản, 01 bản lưu tại cơ sở in hoặc tại cơ sở đăng tải đối với xuất bản phẩm điện tử.""",
        "signatures": """GIÁM ĐỐC
[ký]
Nguyễn Khắc Quốc Bảo""",
    },
    "FORM_6": {
        "header_left": NXB_HEADER + "\nSố: {{so_quyet_dinh}}",
        "place_date": PLACE_DATE,
        "title": "QUYẾT ĐỊNH\nXuất bản xuất bản phẩm\nGIÁM ĐỐC NHÀ XUẤT BẢN KINH TẾ TP. HỒ CHÍ MINH",
        "body": """Căn cứ Luật Xuất bản ngày 20 tháng 11 năm 2012 (được sửa đổi, bổ sung một số điều bởi Luật sửa đổi, bổ sung một số điều của 37 luật có liên quan đến quy hoạch ngày 20 tháng 11 năm 2018);
Căn cứ Nghị định số 195/2013/NĐ-CP ngày 21 tháng 11 năm 2013 của Chính phủ quy định chi tiết một số điều và biện pháp thi hành Luật Xuất bản (được sửa đổi, bổ sung một số điều bởi Nghị định số 150/2018/NĐ-CP ngày 07 tháng 11 năm 2018 của Chính phủ sửa đổi một số Nghị định liên quan đến điều kiện đầu tư kinh doanh và thủ tục hành chính trong lĩnh vực thông tin và truyền thông);
Căn cứ Thông tư số 01/2020/TT-BTTTT ngày 07 tháng 02 năm 2020 của Bộ trưởng Bộ Thông tin và Truyền thông quy định chi tiết và hướng dẫn thi hành một số điều của Luật Xuất bản và Nghị định số 195/2013/NĐ-CP ngày 21/11/2013 của Chính phủ quy định chi tiết một số điều và biện pháp thi hành Luật Xuất bản (được sửa đổi, bổ sung một số điều bởi Thông tư số 23/2023/TT-BTTTT ngày 31 tháng 12 năm 2023 của Bộ trưởng Bộ Thông tin và Truyền thông);
Căn cứ Giấy xác nhận đăng ký xuất bản số {{so_dang_ky}} ngày {{ngay_dang_ky}} của Cục Xuất bản, In và Phát hành;
Theo đề nghị của Tổng biên tập,
# QUYẾT ĐỊNH:
**Điều 1.** Xuất bản xuất bản phẩm có tên: **{{ten_tac_pham}}**
- Tác giả: {{tac_gia}}
- Ngôn ngữ xuất bản: {{ngon_ngu}}
- Khuôn khổ: {{kho_sach}}
- Số trang của xuất bản phẩm in: {{so_trang}} trang.
- Số lượng in (bản): {{so_luong_in}} bản.
- Đối tác liên kết xuất bản: {{doi_tac_lien_ket}}
- Tên biên tập viên: {{bien_tap_vien}}
- Mã số sách tiêu chuẩn quốc tế – ISBN: {{isbn}}
**Điều 2.** Số xác nhận đăng ký xuất bản ghi trên xuất bản phẩm: {{so_dang_ky}}
**Điều 3.** Xuất bản phẩm được in tại: {{nha_in|Nhà in (tên, địa chỉ)}}
**Điều 4.** Quyết định này được lập thành 02 (hai) bản, 01 (một) bản lưu tại nhà xuất bản, 01 (một) bản lưu tại cơ sở in (hoặc đơn vị thực hiện đăng tải xuất bản phẩm điện tử).
Quyết định này có giá trị thực hiện 01 (một) lần đến {{han_quyet_dinh}}, trường hợp bị tẩy xóa, sửa chữa, photocopy không có giá trị thực hiện./.""",
        "signatures": """**Nơi nhận:**
- Như Điều 4;
- Lưu: VT.
---
GIÁM ĐỐC
[ký]
Nguyễn Khắc Quốc Bảo""",
    },
    "FORM_7": {
        "header_left": NXB_HEADER + "\nSố: {{so_hop_dong}}",
        "place_date": "",
        "title": "HỢP ĐỒNG LIÊN KẾT XUẤT BẢN",
        "body": """- Căn cứ Bộ luật Dân sự năm 2015;
- Căn cứ Luật Thương mại ngày 14 tháng 6 năm 2005;
- Căn cứ Luật Xuất bản ngày 20 tháng 11 năm 2012;
- Căn cứ Thông tư số 01/2020/TT-BTTTT ngày 07 tháng 02 năm 2020 của Bộ trưởng Bộ Thông tin và Truyền thông quy định chi tiết và hướng dẫn thi hành một số điều của Luật Xuất bản và Nghị định số 195/2013/NĐ-CP ngày 21/11/2013 của Chính phủ (được sửa đổi, bổ sung một số điều bởi Thông tư số 23/2023/TT-BTTTT ngày 31 tháng 12 năm 2023 của Bộ trưởng Bộ Thông tin và Truyền thông);
- Căn cứ tôn chỉ, mục đích của Nhà xuất bản Kinh tế TP. Hồ Chí Minh quy định tại Giấy phép thành lập nhà xuất bản số 444/GP-BTTTT ngày 08 tháng 9 năm 2015;
Hôm nay, {{ngay_lap}}, tại Nhà xuất bản Kinh tế TP. Hồ Chí Minh, chúng tôi gồm:
## BÊN A: NHÀ XUẤT BẢN KINH TẾ TP. HỒ CHÍ MINH
Địa chỉ: 279 Nguyễn Tri Phương, Phường Diên Hồng, TP. Hồ Chí Minh.
Tài khoản số: 003.610.000.407.2007 tại Ngân hàng TMCP Phương Đông
Mã số thuế: 0311326332
Do Ông: NGUYỄN KHẮC QUỐC BẢO – Chức vụ: Giám đốc làm đại diện
## BÊN B: {{doi_tac_lien_ket}}
Địa chỉ: {{dia_chi_doi_tac}}
Điện thoại: {{doi_tac_dien_thoai|Bên B – Điện thoại}} – Email: {{doi_tac_email|Bên B – Email}}
Do Ông/Bà: {{doi_tac_dai_dien|Bên B – Người đại diện}} – Chức vụ: {{doi_tac_chuc_vu|Bên B – Chức vụ}}
"""
        + CCCD_LINE
        + """
Hai bên thống nhất ký kết hợp đồng liên kết xuất bản với các điều khoản sau:
## ĐIỀU 1. Các tác phẩm liên kết xuất bản
| STT | Tên sách | Số trang | Khổ sách | Thể loại | Số lượng |
| 01 | **{{ten_tac_pham}}**<br>Tác giả: {{tac_gia}} | {{so_trang}} | {{kho_sach}} | {{the_loai}} | {{so_luong_in}} cuốn |
- Số xác nhận đăng ký xuất bản: {{so_dang_ky}}
- Mã số ISBN: {{isbn}}
## ĐIỀU 2. Hình thức liên kết
1. Bên A đảm nhận phần việc xuất bản, bao gồm: thẩm định, biên tập bản thảo, duyệt mẫu bìa, cấp quyết định xuất bản, ký hợp đồng in, nộp lưu chiểu và ký phát hành xuất bản phẩm.
2. Bên B đảm nhận các phần việc: tổ chức bản thảo, ký hợp đồng in, đầu tư toàn bộ kinh phí in xuất bản phẩm với số bản in theo đúng quyết định xuất bản, phát hành xuất bản phẩm, thực hiện đầy đủ nghĩa vụ thuế theo quy định của pháp luật.
## ĐIỀU 3. Quyền tác giả
Bản quyền thuộc về: {{ban_quyen|Bản quyền thuộc về}}
Nếu có tranh chấp về quyền tác giả, Bên B chịu hoàn toàn trách nhiệm và phí, lệ phí tranh chấp với các bên liên quan.
## ĐIỀU 4. Nộp lưu chiểu
Bên B phải nộp xuất bản phẩm lưu chiểu cho Bên A ngay sau khi in xong. Số lượng: {{so_luu_chieu|Số lượng nộp lưu chiểu (cuốn)}} cuốn.
## ĐIỀU 5. Thời điểm phát hành
Bên B chỉ phát hành xuất bản phẩm liên kết sau khi có quyết định phát hành của Bên A.
## ĐIỀU 6. Phí quản lý xuất bản và thanh toán
Phí quản lý xuất bản: {{phi_quan_ly|Phí quản lý xuất bản (số tiền, đồng)}} đồng (Bằng chữ: {{phi_quan_ly_bang_chu|Phí quản lý xuất bản (bằng chữ)}}).
Bên B thanh toán phí quản lý xuất bản bằng hình thức chuyển khoản. Đơn vị thụ hưởng: Nhà xuất bản Kinh tế TP. Hồ Chí Minh. Số tài khoản: 0036100004072007 tại Ngân hàng TMCP Phương Đông. Nội dung: Thanh toan quyet dinh so {{so_quyet_dinh}}. Số tiền: {{phi_quan_ly}} đồng.
## ĐIỀU 7. Thời hiệu Quyết định xuất bản
Quyết định xuất bản có hiệu lực đến hết {{han_quyet_dinh}}. Nếu quá thời hạn trên mà Bên B chưa in xuất bản phẩm thì phải liên hệ với Nhà xuất bản để bàn bạc.
## ĐIỀU 8. Thanh lý hợp đồng
Hợp đồng chấm dứt hiệu lực và mặc nhiên được thanh lý sau khi hai bên đã thực hiện đầy đủ quyền và nghĩa vụ theo quy định trong hợp đồng.
## ĐIỀU 9. Điều khoản thi hành
- Hai bên nghiêm túc thực hiện các điều khoản đã ghi trong hợp đồng. Bên nào vi phạm phải chịu trách nhiệm trước pháp luật;
- Trong quá trình thực hiện hợp đồng, nếu có trở ngại thì hai bên phải kịp thời thông báo cho nhau để cùng giải quyết, lập phụ lục hợp đồng (nếu cần); nếu cần thay đổi trong hợp đồng phải thể hiện bằng văn bản và được hai bên ký kết;
- Hợp đồng có hiệu lực kể từ ngày ký và được lập thành 04 bản có giá trị như nhau, mỗi bên giữ 02 bản./.""",
        "signatures": """ĐẠI DIỆN BÊN A
[ký]
Nguyễn Khắc Quốc Bảo
---
ĐẠI DIỆN BÊN B
[ký]
{{doi_tac_dai_dien}}""",
    },
    "FORM_8": {
        "header_left": "{{nha_in_ten|Bên A – Tên cơ sở in (ghi hoa)}}",
        "place_date": "",
        "title": "HỢP ĐỒNG IN\nSố: {{so_hop_dong_in|Số hợp đồng in}}/HĐI/{{nam}}",
        "body": """- Căn cứ Bộ luật Dân sự số 91/2015/QH13 ngày 24/11/2015 của Quốc hội có hiệu lực kể từ ngày 01/01/2017;
- Căn cứ Luật Thương mại số 36/2005/QH11 ngày 14/6/2005 của Quốc hội có hiệu lực kể từ ngày 01/01/2006;
- Căn cứ Quyết định xuất bản số {{so_quyet_dinh}} cấp ngày {{ngay_quyet_dinh}} của Nhà xuất bản Kinh tế TP. HCM;
- Căn cứ vào khả năng, chức năng, nhiệm vụ và quyền hạn của ba bên.
Hôm nay, {{ngay_lap}}, tại văn phòng Nhà xuất bản Kinh tế TP. Hồ Chí Minh, chúng tôi gồm:
## BÊN A: {{nha_in_ten}}
Địa chỉ: {{nha_in_dia_chi|Bên A – Địa chỉ}}
Tài khoản: {{nha_in_tai_khoan|Bên A – Số tài khoản, ngân hàng}}
Mã số thuế: {{nha_in_mst|Bên A – Mã số thuế}}
Do Ông/Bà: {{nha_in_dai_dien|Bên A – Người đại diện}} – Chức vụ: {{nha_in_chuc_vu|Bên A – Chức vụ}}
## BÊN B: NHÀ XUẤT BẢN KINH TẾ TP. HỒ CHÍ MINH
Địa chỉ: 279 Nguyễn Tri Phương, Phường Diên Hồng, TP. Hồ Chí Minh
Tài khoản số: 003.610.000.407.2007 tại Ngân hàng TMCP Phương Đông
Mã số thuế: 0311326332
Do Ông: NGUYỄN KHẮC QUỐC BẢO – Chức vụ: Giám đốc làm đại diện
## BÊN C: {{ben_c_ten|Bên C – Tác giả / đối tác liên kết}}
Địa chỉ: {{ben_c_dia_chi|Bên C – Địa chỉ}}
Điện thoại: {{ben_c_dien_thoai|Bên C – Điện thoại}}
Sau khi bàn bạc cụ thể, các bên nhất trí ký kết hợp đồng in với các điều khoản sau đây:
## ĐIỀU 1. Nội dung công việc – giá trị hợp đồng
1.1. Bên A nhận in cho Bên B và Bên C ấn phẩm:
| Tên ấn phẩm | Số lượng in | Đơn giá | Thành tiền |
| **{{ten_tac_pham}}**<br>Khổ: {{kho_sach}}<br>Ruột: {{so_trang}} trang; in 2 mặt 1 màu đen; giấy Ford 80 gsm<br>Bìa: 4 trang; giấy Couche 300 gsm; cán PE 1 mặt<br>Đóng cuốn ép keo gáy | {{so_luong_in}} cuốn | {{don_gia|Đơn giá in (đồng/cuốn)}} đồng | {{thanh_tien|Thành tiền (đồng)}} đồng |
| **Tổng cộng** | | | {{thanh_tien}} đồng |
Số tiền bằng chữ: {{thanh_tien_bang_chu|Thành tiền (bằng chữ)}}./.
1.2. Bên C chịu trách nhiệm về yêu cầu đặt in và thanh toán chi phí gia công, in ấn cho Bên A.
## ĐIỀU 2. Vật tư: Do Bên A cung cấp.
## ĐIỀU 3. Giao hàng
- Thời gian giao hàng: 7 – 10 ngày sau khi ký hợp đồng, có giấy phép xuất bản và đồng ý mẫu.
- Địa điểm giao hàng: {{dia_diem_giao_hang|Địa điểm giao hàng}}
- Bên C có trách nhiệm kiểm nhận hàng (về số lượng và chất lượng). Nếu phát hiện hàng kém phẩm chất hoặc không đủ số lượng phải lập biên bản có xác nhận của hai bên.
## ĐIỀU 4. Phương thức thanh toán
- Bên C thanh toán cho Bên A tổng giá trị của hợp đồng là {{thanh_tien}} đồng (Bằng chữ: {{thanh_tien_bang_chu}}) bằng chuyển khoản/tiền mặt một lần theo số lượng thành phẩm thực tế sau khi nhận đủ hàng hóa và hóa đơn.
- Bên B ủy quyền cho Bên C liên hệ với Bên A thanh toán theo giá trị hợp đồng, nhận hàng và hóa đơn GTGT do Bên A cung cấp.
- Nếu Bên C vì bất cứ lý do gì thanh toán chậm cho Bên A thì Bên C phải trả thêm khoản lãi do thanh toán chậm theo mức lãi suất nợ quá hạn do Ngân hàng Nhà nước công bố tại thời điểm áp dụng cho số tiền chậm trả.
- Mọi phí phát sinh khi chuyển tiền thanh toán đến tài khoản Bên A do Bên C chịu.
## ĐIỀU 5. Trách nhiệm các bên
**Trách nhiệm Bên A:**
- Cung cấp toàn bộ vật tư sản xuất cho Bên C.
- Đảm bảo chất lượng sản phẩm, số lượng sản phẩm và tiến độ giao thành phẩm theo yêu cầu đặt in của Bên C.
- Thông báo thời gian sản xuất cho Bên C để Bên C cử người ký duyệt các bản in cho ấn phẩm. Bản in có ký duyệt của Bên C là cơ sở để Bên A thực hiện các công đoạn sản xuất sau và hoàn thành ấn phẩm.
- Quản lý chặt chẽ thành phẩm và bán thành phẩm, không để thành phẩm và bán thành phẩm lưu hành ra bên ngoài trước khi giao hàng cho Bên C.
**Trách nhiệm Bên B:**
- Đảm bảo tính hợp pháp của xuất bản phẩm đúng theo Luật Xuất bản.
**Trách nhiệm Bên C:**
- Chịu chi phí in và phát hành sau khi có lệnh phát hành của Nhà xuất bản.
- Chịu trách nhiệm cung cấp giấy phép xuất bản, bản thảo hoặc maquette có ký duyệt của Bên B cho Bên A.
- Chịu trách nhiệm về nội dung, hình ảnh sử dụng trong các ấn phẩm.
- Thanh toán cho Bên A đúng theo Điều 4 của hợp đồng.
## ĐIỀU 6. Hiệu lực hợp đồng
Hợp đồng này có giá trị kể từ ngày ký và chỉ chính thức hết hiệu lực khi Bên C đã quyết toán xong toàn bộ ấn phẩm và thanh toán công nợ cho Bên A.
## ĐIỀU 7. Điều khoản chung
- Khi hết hạn hợp đồng mà các bên đã thực hiện đầy đủ các nghĩa vụ của mình thì hợp đồng này nghiễm nhiên được thanh lý.
- Ba bên cam kết thực hiện nghiêm túc các điều khoản đã thỏa thuận trong hợp đồng. Mọi sửa đổi, bổ sung các điều khoản của hợp đồng đều phải được thể hiện bằng phụ lục hợp đồng được các bên ký kết.
- Trong quá trình thực hiện hợp đồng, nếu có bất đồng, tranh chấp phát sinh, các bên cùng thương lượng trực tiếp giải quyết. Nếu không thương lượng được, tranh chấp sẽ được đưa ra Tòa án có thẩm quyền giải quyết.
- Hợp đồng này được lập thành 03 bản có giá trị như nhau, mỗi bên giữ 01 bản và có hiệu lực từ ngày ký.""",
        "signatures": """ĐẠI DIỆN BÊN A
[ký]
{{nha_in_dai_dien}}
---
ĐẠI DIỆN BÊN B
GIÁM ĐỐC
[ký]
Nguyễn Khắc Quốc Bảo
---
ĐẠI DIỆN BÊN C
[ký]
{{ben_c_dai_dien|Bên C – Người ký}}""",
    },
    "FORM_9": {
        "header_left": NXB_HEADER + "\nSố: {{so_to_khai|Số tờ khai lưu chiểu}}/LC-CXB-NXBKT",
        "place_date": PLACE_DATE,
        "title": "TỜ KHAI\nNộp xuất bản phẩm lưu chiểu\nvà nộp xuất bản phẩm cho Thư viện Quốc gia Việt Nam",
        "body": """# Kính gửi: Cục Xuất bản và Thư viện
1. Tên xuất bản phẩm nộp lưu chiểu: **{{ten_tac_pham}}**
2. Tác giả: {{tac_gia}}
3. Họ và tên biên tập viên: {{bien_tap_vien}}
4. Số xác nhận đăng ký xuất bản hoặc số giấy phép xuất bản: {{so_dang_ky}}
5. Số quyết định xuất bản: {{so_quyet_dinh}} cấp ngày {{ngay_quyet_dinh}}
6. Số tập: {{so_tap|Số tập}} tập.
7. Lần xuất bản: {{lan_xuat_ban}}
8. Ngôn ngữ dịch (nếu là sách dịch): {{ngon_ngu_dich}}
9. Ngôn ngữ xuất bản: {{ngon_ngu}}
10. Số lượng trang in hoặc dung lượng (byte): {{so_trang}} trang
11. Khuôn khổ hoặc định dạng tệp: {{kho_sach}}
12. Số lượng in: {{so_luong_in}} bản.
13. Tên và địa chỉ cơ sở in (nếu chế bản, in, gia công sau in tại nhiều cơ sở in phải ghi thông tin của từng cơ sở in): {{nha_in|Nhà in (tên, địa chỉ)}}
14. Giá bán lẻ trên xuất bản phẩm: {{gia_ban|Giá bán lẻ}}
15. Địa chỉ website đăng tải hoặc tên nhà cung cấp xuất bản phẩm điện tử: {{xb_dien_tu}}
16. Tên và địa chỉ của đối tác liên kết xuất bản: {{doi_tac_lien_ket}} {{dia_chi_doi_tac}}
17. Mã số sách chuẩn quốc tế – ISBN: {{isbn}}""",
        "signatures": """NGƯỜI NỘP XUẤT BẢN PHẨM
_(Ký, ghi rõ họ tên)_
[ký]
{{nguoi_nop_luu_chieu|Người nộp xuất bản phẩm}}
---
GIÁM ĐỐC
[ký]
Nguyễn Khắc Quốc Bảo
===
NGƯỜI NHẬN XUẤT BẢN PHẨM
_(Ký, ghi rõ họ tên)_
[ký]
---
XÁC NHẬN CỦA CƠ QUAN NHẬN
XUẤT BẢN PHẨM
_……, ngày …… tháng …… năm ……_
[ký]""",
    },
}

SEED_NOTE = "Phiên bản đầu, chuyển từ mẫu Word NXB đang dùng."


def seed_versions(EFormVersion, effective_from) -> int:  # noqa: N803 — model lịch sử trong migration
    created = 0
    for code, data in SEED.items():
        if EFormVersion.objects.filter(code=code).exists():
            continue
        EFormVersion.objects.create(
            code=code,
            version=1,
            effective_from=effective_from,
            orientation="PORTRAIT",
            header_left=data.get("header_left", ""),
            header_right="CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc",
            place_date=data.get("place_date", ""),
            title=data["title"],
            body=data["body"],
            signatures=data.get("signatures", ""),
            change_note=SEED_NOTE,
        )
        created += 1
    return created
