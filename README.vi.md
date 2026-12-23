<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/blackhole-still.webp">
  <img src="assets/blackhole.webp" width="100%" alt="Hố đen vẽ bằng ký tự ASCII xoay chậm, ở giữa là tên nmzint. Khung hình zoom vào cho đến khi tên cuộn xoáy rồi biến mất.">
</picture>

# Trần Nhật Minh

**Lập trình viên fullstack, thiên về frontend** &nbsp;·&nbsp; Sinh viên Kỹ thuật phần mềm, Đại học Sài Gòn

**Đang tìm vị trí thực tập fullstack** &nbsp;·&nbsp; [minhmamu9559@gmail.com](mailto:minhmamu9559@gmail.com)

[Dự án](#dự-án) &nbsp;·&nbsp; [Đóng góp](#đóng-góp) &nbsp;·&nbsp; [Kỹ năng](#kỹ-năng) &nbsp;·&nbsp; [Học vấn](#học-vấn) &nbsp;·&nbsp; [Liên hệ](#liên-hệ) &nbsp;·&nbsp; [English](README.md)

Mình làm web dùng thấy mượt và dễ bảo trì. Mình viết kiến trúc ra trước, code sau, rồi trau chuốt những chỗ người dùng chạm vào.

<br>

## Dự án

### [Smart Wardrobe](https://eniac-beta.vercel.app/welcome)

*Hackathon SGU 2026, đội ENIAC (5 người)*

Phòng thử đồ ảo. Nhập số đo, mặc đồ cho ma-nơ-canh 3D, và để trợ lý AI gợi ý bộ phối từ tủ đồ của bạn, hợp với thời tiết nơi bạn ở.

- Ma-nơ-canh theo đúng số đo của bạn, xoay xem được bộ đồ từ mọi phía
- Tải một tấm ảnh lên, AI tách từng món đồ vào tủ
- Dùng được ở chế độ khách, trên điện thoại, giao diện sáng hoặc tối

**Công nghệ:** React, TypeScript, Three.js, Tailwind CSS, Firebase, Express, Gemini API

**[Mở trang web](https://eniac-beta.vercel.app/welcome)** &nbsp;·&nbsp; [Mã nguồn](https://github.com/dtn-cntt-sgu/hackathon2026-ENIAC) &nbsp;·&nbsp; [Kiến trúc](https://github.com/dtn-cntt-sgu/hackathon2026-ENIAC/blob/main/architecture/kien-truc.md)

### [Nhạc Việt](https://github.com/TreConTapViet/HAYLANGNGHEANHDI)

*Dự án cá nhân*

Trình nghe nhạc kiểu đĩa than cho 16 nghệ sĩ trẻ Việt Nam. Không đăng ký, không cookie: chọn nghệ sĩ là đĩa bắt đầu quay.

- Vuốt đĩa để chuyển bài, điều khiển từ màn hình khoá, chia sẻ link tới từng bài
- Tìm kiếm không cần gõ dấu
- Thiết kế theo mục tiêu 60 fps trên điện thoại tầm trung: chuyển động chỉ dùng `transform` và `opacity`, trình phát video chỉ tải khi chạm lần đầu

**Công nghệ:** React, TypeScript, Zustand, Motion, Media Session API

[Mã nguồn](https://github.com/TreConTapViet/HAYLANGNGHEANHDI) &nbsp;·&nbsp; [Tài liệu thiết kế](https://github.com/TreConTapViet/HAYLANGNGHEANHDI/tree/main/docs)

<br>

## Đóng góp

<p><a href="https://trecontapviet.github.io/TreConTapViet/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/contributions-still.svg">
    <img src="assets/contributions.svg" width="100%" alt="Đóng góp GitHub là các ký tự xanh bay quanh hố đen, bên cạnh là những ngày nhiều nhất">
  </picture>
</a></p>

<p><a href="https://trecontapviet.github.io/TreConTapViet/#claude">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/claude-code-still.svg">
    <img src="assets/claude-code.svg" width="100%" alt="Hoạt động với Claude Code là các ký tự cam bay quanh hố đen, bên cạnh là những ngày nhiều nhất">
  </picture>
</a></p>

Mỗi ký tự là một đóng góp, quỹ đạo gần tâm nhất là ngày hoạt động mới nhất. Cả hai hình cập nhật liên tục khi mình làm việc, và phát sáng khi mình vượt kỷ lục ngày. [Mở bản tương tác](https://trecontapviet.github.io/TreConTapViet/) để xem từng ngày.

**[Đội ENIAC](https://github.com/TreConTapViet/ENIAC/commits/main)**, Smart Wardrobe

- [Bộ tài liệu kiến trúc](https://github.com/TreConTapViet/ENIAC/commit/8c51b3d8937d6b9ef77fb8103599783c3a786dd7): sơ đồ C4 và UML, mô hình phân quyền, 6 quyết định kiến trúc (ADR)
- [Tài khoản khách](https://github.com/TreConTapViet/ENIAC/commit/0da6e98fc891947bf83a0fab7bdd67efc1e25b80) nâng cấp thành tài khoản thật mà không mất dữ liệu, lưu trên máy trước rồi mới đồng bộ Firestore
- [Thời tiết thật cho 34 tỉnh thành](https://github.com/TreConTapViet/ENIAC/commit/b99bffe38de470d88d0cb01134481dd4e32ef50e) trong một lần gọi có cache, có dự phòng khi dịch vụ lỗi
- [Giao diện sáng/tối](https://github.com/TreConTapViet/ENIAC/commit/99e96de0502f4e2ae0596aae8d80390c6b43611c) dùng chung một nguồn, và [bố cục điện thoại](https://github.com/TreConTapViet/ENIAC/commit/9d6275d829817ef8321532e4a05063a50656343a)
- [Bong bóng chat kéo thả](https://github.com/TreConTapViet/ENIAC/commit/825b9e1d7a8b0f280546b9933a3ff090b0b61a3e) cho trợ lý AI

Mình code cùng Claude Code và ghi công rõ ràng: [xem các commit làm chung](https://github.com/search?q=repo%3ATreConTapViet%2FENIAC+%22Co-Authored-By%3A+Claude%22&type=commits).

<br>

## Kỹ năng

- **Frontend:** React, TypeScript, JavaScript, Vite, Tailwind CSS, Motion, Three.js
- **Backend:** Node.js, Express, Firebase Authentication, Firestore, security rules
- **AI:** Gemini API, Claude Code
- **Cách làm việc:** Tài liệu kiến trúc, ADR, unit test cho logic chính, ngân sách hiệu năng, accessibility
- **Ngôn ngữ:** Tiếng Việt (bản ngữ), tiếng Anh (Aptis B1)

<br>

## Học vấn

**Đại học Sài Gòn (SGU)**, TP. Hồ Chí Minh<br>
Kỹ thuật phần mềm, khoá K26

<br>

## Liên hệ

Mình đang tìm vị trí thực tập fullstack. Cách liên hệ nhanh nhất là email: **[minhmamu9559@gmail.com](mailto:minhmamu9559@gmail.com)**
