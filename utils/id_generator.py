from typing import Iterable


def generate_next_id(prefix: str, existing_ids: Iterable[str], width: int = 3) -> str:
    # Kiểm tra phần hậu tố sau prefix đều là chữ số để tránh nhầm 'T' với 'TS' hoặc 'TR'
    prefix_len = len(prefix)
    max_num = 0
    for item_id in existing_ids:
        if item_id.startswith(prefix):
            suffix = item_id[prefix_len:]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return f"{prefix}{max_num + 1:0{width}d}"
