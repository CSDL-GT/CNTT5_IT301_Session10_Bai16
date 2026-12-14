# Phân tích và thiết kế: giải nén chuỗi lệnh robot

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `decode_v1(commands)` | `commands`: `str` chứa chuỗi lệnh nén (hoặc rỗng `""`) | `str`: chuỗi bước đi `L`, `R`, `U`, `D` đã giải nén đầy đủ (vd: `"2[L3[R]]D"` $\rightarrow$ `"LRRRLRRRD"`) | - Bẫy 1: `"10[U]"` $\rightarrow$ `"UUUUUUUUUU"`, `"R2[]L"` $\rightarrow$ `"RL"`, `""` $\rightarrow$ `""`<br>- Bẫy 2, 3, 4: báo `ValueError("Chuỗi lệnh không hợp lệ")`<br>- Bẫy 5 (lồng 3.000 tầng): có thể báo `RecursionError` do vượt giới hạn khung gọi đệ quy |
| `decode_v2(commands)` | `commands`: `str` chứa chuỗi lệnh nén (hoặc rỗng `""`) | `str`: chuỗi bước đi `L`, `R`, `U`, `D` đã giải nén đầy đủ, khớp 100% với `decode_v1` | - Bẫy 1: `"10[U]"` $\rightarrow$ `"UUUUUUUUUU"`, `"R2[]L"` $\rightarrow$ `"RL"`, `""` $\rightarrow$ `""`<br>- Bẫy 2, 3, 4: báo `ValueError("Chuỗi lệnh không hợp lệ")`<br>- Bẫy 5 (lồng 3.000 tầng): giải nén bình thường thành `"R"` không báo `RecursionError` |
| `route_message(commands)` | `commands`: `str` chứa chuỗi lệnh nén | `str`: `"<số_bước> bước: <chuỗi>"` (nếu `len > 12`, chỉ lấy 12 ký tự đầu kèm `"..."`, vd: `"20 bước: RRRRRRRRRRRR..."`) | - Bẫy 1: `"10[U]"` $\rightarrow$ `"10 bước: UUUUUUUUUU"`, `"R2[]L"` $\rightarrow$ `"2 bước: RL"`<br>- Bẫy 2, 3, 4: `"Từ chối: Chuỗi lệnh không hợp lệ"`<br>- Bẫy 5 (lồng 3.000 tầng): `"1 bước: R"` nhanh dưới 2 giây |

---

## 2. Giải pháp 1

**Ý tưởng:** Phân tích đệ quy theo từng khối ngoặc (Recursive Descent). Duyệt chuỗi bằng chỉ số `idx`; khi gặp một số nguyên dương theo sau là dấu `[`, hàm gọi đệ quy giải nén phần bên trong cho đến khi gặp dấu `]` tương ứng, rồi nhân chuỗi kết quả con với số lần lặp.

**Minh họa trên ví dụ `2[L3[R]]D`:**
* Tầng ngoài đọc `2[`, gọi đệ quy vào bên trong:
  * Đọc `L` $\rightarrow$ tích lũy `"L"`.
  * Đọc `3[`, gọi đệ quy vào bên trong: đọc `R` $\rightarrow$ gặp `]`, trả về `"R"`, nhân `3` $\rightarrow$ `"RRR"`.
  * Tích lũy thành `"LRRR"`, gặp `]` của tầng ngoài $\rightarrow$ trả về `"LRRR"`, nhân `2` $\rightarrow$ `"LRRRLRRR"`.
* Quay lại ngoài cùng đọc `D` $\rightarrow$ ghép được `"LRRRLRRRD"`.

**Mã giả:**
```text
hàm parse_block(commands, idx, expect_close):
    parts = []
    while idx < len(commands):
        ch = commands[idx]
        nếu ch thuộc {'L', 'R', 'U', 'D'}:
            parts.append(ch)
            idx += 1
        ngược lại nếu ch là chữ số:
            đọc toàn bộ các chữ số liên tiếp thành repeat_count
            nếu repeat_count <= 0 hoặc idx >= len(commands) hoặc commands[idx] != '[':
                báo ValueError("Chuỗi lệnh không hợp lệ")
            inner, idx = parse_block(commands, idx + 1, True)
            parts.append(inner * repeat_count)
        ngược lại nếu ch == ']':
            nếu không expect_close:
                báo ValueError("Chuỗi lệnh không hợp lệ")
            trả về "".join(parts), idx + 1
        ngược lại:
            báo ValueError("Chuỗi lệnh không hợp lệ")
    nếu expect_close:
        báo ValueError("Chuỗi lệnh không hợp lệ")
    trả về "".join(parts), idx
```

---

## 3. Giải pháp 2

**Ý tưởng:** Dùng ngăn xếp lặp (Iterative Stack) để lưu trạng thái của từng tầng ngoặc mà không cần gọi đệ quy. Khi gặp `[`, đẩy cặp `(chuỗi_tích_lũy_tầng_trước, số_lần_lặp)` lên stack và đặt lại bộ tích lũy cho khối mới; khi gặp `]`, lấy đỉnh stack ra và ghép `chuỗi_trước + chuỗi_bên_trong * số_lần_lặp`.

**Minh họa trên ví dụ `2[L3[R]]D`:**
* Đọc `2` rồi `[` $\rightarrow$ đẩy `("", 2)` vào stack.
* Đọc `L` $\rightarrow$ tích lũy hiện tại là `"L"`.
* Đọc `3` rồi `[` $\rightarrow$ đẩy `("L", 3)` vào stack, đặt lại tích lũy hiện tại thành `""`.
* Đọc `R` $\rightarrow$ tích lũy hiện tại là `"R"`.
* Gặp `]` $\rightarrow$ pop `("L", 3)`, tạo `"L" + "R" * 3 = "LRRR"`.
* Gặp `]` $\rightarrow$ pop `("", 2)`, tạo `"" + "LRRR" * 2 = "LRRRLRRR"`.
* Đọc `D` $\rightarrow$ kết quả cuối cùng là `"LRRRLRRRD"`.

**Mã giả:**
```text
hàm decode_v2(commands):
    stack = []
    current_parts = []
    num_buffer = ""
    duyệt từng ký tự ch trong commands:
        nếu ch là chữ số:
            num_buffer += ch
        ngược lại nếu ch == '[':
            nếu num_buffer rỗng hoặc int(num_buffer) <= 0:
                báo ValueError("Chuỗi lệnh không hợp lệ")
            stack.append(("".join(current_parts), int(num_buffer)))
            current_parts = []
            num_buffer = ""
        ngược lại nếu ch == ']':
            nếu num_buffer không rỗng hoặc stack rỗng:
                báo ValueError("Chuỗi lệnh không hợp lệ")
            prev_prefix, repeat_count = stack.pop()
            current_parts = [prev_prefix, "".join(current_parts) * repeat_count]
        ngược lại nếu ch thuộc {'L', 'R', 'U', 'D'}:
            nếu num_buffer không rỗng:
                báo ValueError("Chuỗi lệnh không hợp lệ")
            current_parts.append(ch)
        ngược lại:
            báo ValueError("Chuỗi lệnh không hợp lệ")
    nếu num_buffer không rỗng hoặc stack không rỗng:
        báo ValueError("Chuỗi lệnh không hợp lệ")
    trả về "".join(current_parts)
```

---

## 4. Đo thời gian và số thao tác

| Kích thước | Giải pháp 1 (giây) | Giải pháp 2 (giây) | Số thao tác GP1 | Số thao tác GP2 |
|---|---|---|---|---|
| Lồng `1[...]` 1.000 tầng | `RecursionError` | `0.001353` | — *(lỗi đệ quy)* | `5.001` |
| Lồng `1[...]` 2.000 tầng | `RecursionError` | `0.002685` | — *(lỗi đệ quy)* | `10.001` |
| Lồng `1[...]` 4.000 tầng | `RecursionError` | `0.005534` | — *(lỗi đệ quy)* | `20.001` |
| Chuỗi phẳng 100.000 ký tự | `0.023795` | `0.033826` | `100.000` | `100.000` |

* **Phiên bản Python và máy đo:** Python `3.10.16` (GCC 12.2.0), đo bằng `timeit.timeit` trên môi trường thực thi Python chuẩn.

---

## 5. So sánh

| Tiêu chí | Giải pháp 1 | Giải pháp 2 |
|---|---|---|
| Thời gian (Big-O) | $O(N + M)$ ($N$: độ dài chuỗi nén, $M$: độ dài chuỗi giải nén) | $O(N + M)$ |
| Bộ nhớ phụ (Big-O) | $O(D + M)$ ($D$: độ sâu lồng ngoặc) | $O(D + M)$ |
| Kết quả đo | Nhanh trên chuỗi phẳng 100k (`~0.024s`), nhưng gặp `RecursionError` từ độ sâu 1.000 tầng | Không gặp lỗi đệ quy; 4.000 tầng chạy chỉ `~0.0055s`, chuỗi phẳng 100k chạy `~0.034s` |
| Dễ đọc, dễ bảo trì | Tách khối đệ quy tự nhiên, song dễ vướng giới hạn khung gọi hàm | Trạng thái tập trung ở `stack` và biến lặp, rõ ràng khi xử lý nhiều tầng sâu |
| Phù hợp với bối cảnh | Kém an toàn cho robot khi nhận chuỗi lỗi lồng tới 3.000 tầng | Rất phù hợp vì tránh được `RecursionError` giữa chừng trên bộ điều khiển robot |

* **Giải pháp được chọn và lý do:** Chọn **Giải pháp 2 (`decode_v2`)** cho `route_message`. Lý do chính là yêu cầu vận hành của robot: chuỗi lệnh có thể lồng tới 3.000 tầng và bộ giải nén tuyệt đối không được dừng giữa chừng do lỗi nội tại như `RecursionError` — giải pháp ngăn xếp lặp lưu trạng thái trên heap/list của Python nên xử lý an toàn 3.000–4.000 tầng trong vài mili-giây.

---

## 6. Chạy tay

Chạy tay trên chuỗi **`2[L3[R]]D`**:

| Ký tự | Giải pháp 1 (lời gọi / biến) | Giải pháp 2 (`stack`, `current_parts`, `num_buffer`) |
|---|---|---|
| `2` | Đọc số lặp `repeat_count = 2` | `stack=[]`, `current_parts=[]`, `num_buffer="2"` |
| `[` | Gọi `parse_block(idx=2, expect_close=True)` | `stack=[("", 2)]`, `current_parts=[]`, `num_buffer=""` |
| `L` | `parts = ["L"]` | `stack=[("", 2)]`, `current_parts=["L"]`, `num_buffer=""` |
| `3` | Đọc số lặp `repeat_count = 3` | `stack=[("", 2)]`, `current_parts=["L"]`, `num_buffer="3"` |
| `[` | Gọi `parse_block(idx=5, expect_close=True)` | `stack=[("", 2), ("L", 3)]`, `current_parts=[]`, `num_buffer=""` |
| `R` | `parts = ["R"]` | `stack=[("", 2), ("L", 3)]`, `current_parts=["R"]`, `num_buffer=""` |
| `]` | Trả về `"R"`, ghép `"R" * 3 = "RRR"` vào `parts` của tầng 2 (`["L", "RRR"]`) | Pop `("L", 3)` $\rightarrow$ `stack=[("", 2)]`, `current_parts=["L", "RRR"]`, `num_buffer=""` |
| `]` | Trả về `"LRRR"`, ghép `"LRRR" * 2 = "LRRRLRRR"` vào `parts` của tầng 1 | Pop `("", 2)` $\rightarrow$ `stack=[]`, `current_parts=["", "LRRRLRRR"]`, `num_buffer=""` |
| `D` | `parts` ngoài cùng thêm `"D"` $\rightarrow$ trả về `"LRRRLRRRD"` | `stack=[]`, `current_parts=["", "LRRRLRRR", "D"]` $\rightarrow$ `"LRRRLRRRD"` |

* **Độ sâu lồng lớn nhất mỗi giải pháp chịu được:**
  * **Giải pháp 1 (`decode_v1`):** Bị giới hạn bởi độ sâu ngăn xếp cuộc gọi của Python (`sys.getrecursionlimit()`, mặc định khoảng 1.000 khung gọi; với mỗi tầng tốn thêm vài khung gọi nội bộ nên thường lỗi ngay ở khoảng vài trăm đến ~1.000 tầng).
  * **Giải pháp 2 (`decode_v2`):** Chịu được độ sâu lớn (3.000–4.000+ tầng dễ dàng), chỉ bị giới hạn bởi dung lượng bộ nhớ khả dụng của máy.