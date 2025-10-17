import mwxml
import mwparserfromhell
import gzip
import bz2
import re
import os
from tqdm import tqdm
from concurrent.futures import ProcessPoolExecutor, as_completed


# ==== Hàm làm sạch từng bài ====
def clean_wikitext(raw_text: str) -> str:
    """Làm sạch wikitext: xóa template, link, html, ref, format."""
    if not raw_text:
        return ""
    try:
        wikicode = mwparserfromhell.parse(raw_text)
    except Exception:
        return ""  # bỏ qua bài lỗi cú pháp
    for template in wikicode.filter_templates():
        wikicode.remove(template)
    text = str(wikicode)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\[\[([^|\]]*\|)?([^\]]+)\]\]", r"\2", text)
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ==== Hàm xử lý batch con trong tiến trình phụ ====
def process_batch(batch):
    """Nhận danh sách (title, text) → trả về list (title, cleaned_text)"""
    result = []
    for title, text in batch:
        cleaned = clean_wikitext(text)
        if len(cleaned) >= 200:  # bỏ bài ngắn
            result.append((title, cleaned))
    return result


# ==== Hàm chính: đọc dump và chạy song song ====
def stream_clean_wikidump_parallel(
    input_bz2_path: str,
    output_gz_path: str,
    batch_size: int = 500,
    max_workers: int | None = None,
    limit: int | None = None,
):
    """
    Đọc dump theo luồng → chia batch → xử lý song song bằng ProcessPoolExecutor
    Viết ra file nén .gz từng phần để tiết kiệm RAM.
    """
    # ✅ FIX: mở đúng cách bằng bz2 để giải nén theo luồng
    with bz2.open(input_bz2_path, "rb") as f:
        dump = mwxml.Dump.from_file(f)

        batch = []
        total_written = 0

        with gzip.open(output_gz_path, "wt", encoding="utf-8") as out, \
             ProcessPoolExecutor(max_workers=max_workers) as executor:

            futures = []
            pbar = tqdm(desc="Đang xử lý Wikipedia dump...", unit="bài")

            for page in dump:
                if page.namespace != 0:
                    continue  # bỏ trang thảo luận, media, user,...

                for rev in page:
                    text = rev.text or ""
                    batch.append((page.title, text))
                    break  # chỉ lấy revision mới nhất

                if len(batch) >= batch_size:
                    futures.append(executor.submit(process_batch, batch))
                    batch = []

                # Giới hạn test
                if limit and total_written >= limit:
                    break

                # Thu hồi kết quả khi quá nhiều future đang chờ
                while len(futures) > max_workers * 2:
                    done, futures = futures[:1], futures[1:]
                    for f in done:
                        for title, cleaned in f.result():
                            out.write(f"{title}\t{cleaned}\n")
                            total_written += 1
                            pbar.update(1)

            # xử lý batch cuối cùng
            if batch:
                futures.append(executor.submit(process_batch, batch))

            # ghi nốt kết quả còn lại
            for f in as_completed(futures):
                for title, cleaned in f.result():
                    out.write(f"{title}\t{cleaned}\n")
                    total_written += 1
                    pbar.update(1)

            pbar.close()

    print(f"✅ Hoàn tất: {total_written:,} bài. Lưu tại: {output_gz_path}")


# ==== Ví dụ chạy ====
if __name__ == "__main__":
    stream_clean_wikidump_parallel(
        input_bz2_path="viwiki-20251001-pages-articles-multistream.xml.bz2",
        output_gz_path="viwiki_cleaned_parallel.tsv.gz",
        batch_size=1000,     # tăng nếu RAM đủ (1000–2000 bài/lần)
        max_workers=max(1, os.cpu_count() - 1),  # tránh crash nếu chỉ có 1 CPU
        limit=None           # hoặc đặt ví dụ 20000 để test nhanh
    )
