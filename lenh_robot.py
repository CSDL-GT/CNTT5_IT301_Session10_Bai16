"""Giải nén chuỗi lệnh di chuyển cho robot xếp hàng trong kho Tiki."""

VALID_MOVES = {"L", "R", "U", "D"}


def decode_v1(commands):
    """Giải pháp 1: Đệ quy phân tích theo tầng ngoặc (Recursive Descent).
    Ý tưởng: Duyệt chuỗi bằng chỉ số; khi gặp cụm <số>[ thì gọi đệ quy giải nén phần bên trong
    cho tới dấu ']' tương ứng rồi nhân lặp theo số lần.
    Độ phức tạp: Thời gian O(N + M), bộ nhớ phụ O(D + M) (N: độ dài chuỗi nén, M: độ dài chuỗi
    kết quả, D: độ sâu lồng ngoặc; có thể gặp RecursionError khi D lớn như 3.000).
    """
    if not isinstance(commands, str):
        raise ValueError("Chuỗi lệnh không hợp lệ")

    length = len(commands)

    def parse_block(idx, expect_close):
        parts = []
        while idx < length:
            ch = commands[idx]
            if ch in VALID_MOVES:
                parts.append(ch)
                idx += 1
            elif ch.isdigit():
                num_start = idx
                while idx < length and commands[idx].isdigit():
                    idx += 1
                repeat_count = int(commands[num_start:idx])
                if repeat_count <= 0 or idx >= length or commands[idx] != "[":
                    raise ValueError("Chuỗi lệnh không hợp lệ")
                # Bỏ qua '[' và giải nén khối bên trong
                inner_text, idx = parse_block(idx + 1, True)
                if inner_text:
                    parts.append(inner_text * repeat_count)
            elif ch == "]":
                if not expect_close:
                    raise ValueError("Chuỗi lệnh không hợp lệ")
                return "".join(parts), idx + 1
            else:
                # Ký tự lạ hoặc '[' đứng đơn lẻ không có số lần lặp hợp lệ
                raise ValueError("Chuỗi lệnh không hợp lệ")

        if expect_close:
            raise ValueError("Chuỗi lệnh không hợp lệ")
        return "".join(parts), idx

    result, _ = parse_block(0, False)
    return result


def decode_v2(commands):
    """Giải pháp 2: Ngăn xếp lặp (Iterative Stack).
    Ý tưởng: Dùng ngăn xếp lưu cặp (tiền_tố_tầng_trước, số_lần_lặp). Gặp '[' thì đẩy ngữ cảnh
    hiện tại vào stack; gặp ']' thì pop ngữ cảnh ra và ghép chuỗi.
    Độ phức tạp: Thời gian O(N + M), bộ nhớ phụ O(D + M); dùng vòng lặp nên chịu được chuỗi
    lồng 3.000 tầng mà không bị RecursionError.
    """
    if not isinstance(commands, str):
        raise ValueError("Chuỗi lệnh không hợp lệ")

    stack = []
    current_parts = []
    num_buffer = ""
    has_moves_in_segment = False
    idx = 0
    length = len(commands)

    while idx < length:
        ch = commands[idx]
        if ch.isdigit():
            # Không cho phép số xuất hiện sau các bước đi mà không mở ngoặc (vd: 3R, 2[R]3)
            if has_moves_in_segment:
                raise ValueError("Chuỗi lệnh không hợp lệ")
            num_buffer += ch
        elif ch == "[":
            if num_buffer == "":
                raise ValueError("Chuỗi lệnh không hợp lệ")
            repeat_count = int(num_buffer)
            if repeat_count <= 0:
                raise ValueError("Chuỗi lệnh không hợp lệ")
            # Lưu chuỗi tích lũy ở tầng hiện tại và số lần lặp để mở khối mới
            stack.append(("".join(current_parts), repeat_count))
            current_parts = []
            num_buffer = ""
            has_moves_in_segment = False
        elif ch == "]":
            if num_buffer != "" or not stack:
                raise ValueError("Chuỗi lệnh không hợp lệ")
            # Đóng khối: nối phần đã tích lũy trước '[' với nội dung trong ngoặc nhân số lần lặp
            prev_prefix, repeat_count = stack.pop()
            expanded = "".join(current_parts) * repeat_count
            current_parts = [prev_prefix, expanded]
            has_moves_in_segment = True
        elif ch in VALID_MOVES:
            if num_buffer != "":
                raise ValueError("Chuỗi lệnh không hợp lệ")
            current_parts.append(ch)
            has_moves_in_segment = True
        else:
            raise ValueError("Chuỗi lệnh không hợp lệ")
        idx += 1

    if num_buffer != "" or stack:
        raise ValueError("Chuỗi lệnh không hợp lệ")

    return "".join(current_parts)


def route_message(commands):
    """Thông báo cho bảng điều khiển robot, dùng giải pháp đã chọn."""
    try:
        decoded = decode_v2(commands)
    except ValueError:
        return "Từ chối: Chuỗi lệnh không hợp lệ"

    step_count = len(decoded)
    if step_count > 12:
        preview = decoded[:12] + "..."
    else:
        preview = decoded
    return f"{step_count} bước: {preview}"


if __name__ == "__main__":
    for cmd in ("3[R]U", "2[L3[R]]D", "10[U]", "R2[]L", "3[R", "2]R", "0[R]", "2[x]"):
        print(f"{cmd!r:12} -> {route_message(cmd)}")
    print("Lồng 3.000 tầng:", route_message("1[" * 3000 + "R" + "]" * 3000))