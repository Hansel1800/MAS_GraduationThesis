"""
Script seed dữ liệu ngành học vào ChromaDB + PostgreSQL.
Tạo ~70 documents (4 loại × 17 ngành + summary chunks).

Chạy:
  cd d:\Graduation_Thesis
  $env:PYTHONPATH="d:\Graduation_Thesis"
  .\.venv\Scripts\python.exe server/scripts/seed_hvnh_majors.py

Chiến lược sinh chunks:
  - DOC TYPE 1: Tổng quan ngành (tuyển sinh + chỉ tiêu + điểm chuẩn)
  - DOC TYPE 2: Cơ hội nghề nghiệp chi tiết
  - DOC TYPE 3: Kỹ năng cần thiết + chương trình học định hướng
  - DOC TYPE 4: So sánh ngành liên quan + lời khuyên chọn ngành
  - DOC TYPE 5: Summary tổng hợp toàn bộ 17 ngành (3-4 chunks)
  → Tổng ước tính: 17×4 + 4 = ~72 chunks
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from server.data.hvnh_majors import HVNH_MAJORS
from server.services.embedding_engine import (
    ingest_text_to_collection, COLLECTION_MAJORS,
    get_or_create_collection, get_chroma_client
)
from server.core.logging_config import setup_logger

logger = setup_logger("script.seed_majors")


# ──────────────────────────────────────────────────────
# Template builders — sinh 4 loại document per major
# ──────────────────────────────────────────────────────

def build_doc_tuyen_sinh(code: str, info: dict) -> str:
    """Document 1: Tuyển sinh — điểm chuẩn, tổ hợp, chỉ tiêu."""
    score_2023 = info.get("admission_score_2023") or "Chưa có thông tin"
    score_2024 = info.get("admission_score_2024") or "Chưa có thông tin"
    return f"""# Thông tin tuyển sinh ngành {info['name']} — Học viện Ngân hàng (HVNH)
Mã ngành: {code}

## Chỉ tiêu & Điểm chuẩn
- Chỉ tiêu tuyển sinh: {info['quota']} sinh viên/năm
- Tổ hợp xét tuyển: {', '.join(info['subject_groups'])}
- Điểm chuẩn năm 2023: {score_2023}
- Điểm chuẩn năm 2024: {score_2024}

## Phương thức xét tuyển
Học viện Ngân hàng xét tuyển ngành {info['name']} theo các phương thức:
1. Xét điểm thi tốt nghiệp THPT (ưu tiên)
2. Xét học bạ THPT (kết hợp điểm trung bình các môn)
3. Xét điểm thi đánh giá năng lực (ĐGNL – ĐHQGHN, ĐHQGTPHCM)

## Lưu ý khi đăng ký
- Thí sinh cần đáp ứng điều kiện sức khoẻ và hạnh kiểm
- Điểm chuẩn có thể thay đổi theo từng năm tùy số lượng thí sinh đăng ký
- Ngành {info['name']} thuộc nhóm ngành {"kinh tế & quản lý" if code.startswith(("ACT","BANK","BUS","FIN","ECON")) else "công nghệ & khoa học" if code.startswith(("IT","DS","MIS")) else "luật & ngoại ngữ" if code.startswith(("LAW","FL","IB")) else "chuyên ngành"} tại HVNH
""".strip()


def build_doc_nghe_nghiep(code: str, info: dict) -> str:
    """Document 2: Nghề nghiệp — chỉ dùng dữ liệu từ hvnh_majors.py (không bịa)."""
    career_list = "\n".join(f"- {c}" for c in info['career_paths'])
    job_keywords = ', '.join(info['related_jobs'])

    return f"""# Cơ hội nghề nghiệp ngành {info['name']} — HVNH (Mã: {code})

> Dữ liệu tổng hợp từ thông tin ngành nghề thực tế, không phải cam kết chính thức từ HVNH.

## Các vị trí việc làm phổ biến
{career_list}

## Từ khoá tìm việc phù hợp với ngành {info['name']}
{job_keywords}

## Lĩnh vực hoạt động chính
Sinh viên tốt nghiệp ngành {info['name']} thường làm việc trong các lĩnh vực: {'tài chính, ngân hàng, bảo hiểm' if code.startswith(('BANK','FIN','ACT','ECON')) else 'công nghệ thông tin, fintech, ngân hàng số' if code.startswith(('IT','DS','MIS','FIN03','BANK03')) else 'thương mại quốc tế, logistics, xuất nhập khẩu' if code.startswith(('IB','FL')) else 'pháp lý, tuân thủ, hành chính' if code.startswith('LAW') else 'kinh doanh, quản trị, marketing'}.

## Lưu ý khi tìm việc
- Tham khảo kỹ mô tả vị trí trước khi ứng tuyển
- Bổ sung chứng chỉ chuyên ngành để nâng cao cạnh tranh
- HVNH có hỗ trợ kết nối doanh nghiệp qua trung tâm hỗ trợ sinh viên
""".strip()


def build_doc_ky_nang(code: str, info: dict) -> str:
    """Document 3: Kỹ năng cần thiết + học gì tại HVNH."""
    skills_map = {
        "ACT02": ["Phần mềm kế toán (MISA, Fast, SAP)", "Excel nâng cao", "Phân tích báo cáo tài chính", "Luật thuế, kế toán"],
        "ACT04": ["Chuẩn mực kế toán quốc tế (IFRS, VAS)", "Audit methodology", "CPA/ACCA (khuyến khích)", "Tư duy phân tích rủi ro"],
        "BANK02": ["Thẩm định tín dụng", "CRM hệ thống ngân hàng", "Quy chế hoạt động ngân hàng", "Ngoại ngữ (ưu tiên)"],
        "BANK03": ["Python, SQL cơ bản", "API Banking", "UX/UI tư duy", "Phân tích dữ liệu hành vi khách hàng"],
        "BUS02": ["Quản lý dự án (PMP, Agile)", "Tư duy chiến lược", "Kỹ năng thuyết trình", "CRM, ERP"],
        "BUS03": ["Ngoại ngữ (Anh, Nhật, Hàn)", "Kỹ năng chăm sóc khách hàng", "Phần mềm quản lý khách sạn (Opera)"],
        "BUS07": ["Google Ads, Facebook Ads", "SEO/SEM", "Canva, Adobe", "Marketing Analytics", "Content creation"],
        "DS01": ["Python, R", "Machine Learning cơ bản", "Tableau/Power BI", "SQL", "Thống kê ứng dụng"],
        "ECON01": ["Phân tích chứng khoán (CFA khuyến khích)", "Bloomberg Terminal", "Excel tài chính", "Mô hình định giá"],
        "FIN02": ["Phân tích báo cáo tài chính", "Excel nâng cao", "Kiến thức bảo hiểm & ngân hàng", "Mô hình tài chính"],
        "FIN03": ["Lập trình cơ bản (Python, Java)", "Blockchain cơ bản", "Kiến thức bảo mật thanh toán", "API tích hợp"],
        "FL01": ["IELTS 7.0+ (ưu tiên)", "Kỹ năng phiên dịch", "Kiến thức tài chính-ngân hàng bằng tiếng Anh"],
        "IB01": ["Anh văn thương mại", "Incoterms", "Thủ tục hải quan", "Đàm phán quốc tế"],
        "IB02": ["Phần mềm logistics (SAP TM, Oracle)", "Quản lý kho WMS", "Kỹ năng đàm phán vận chuyển"],
        "IT01": ["Java/Python/JavaScript", "Cloud (AWS/Azure/GCP)", "Docker, Kubernetes", "Git, CI/CD", "An ninh mạng cơ bản"],
        "LAW01": ["Soạn thảo văn bản pháp lý", "Luật dân sự, thương mại, ngân hàng", "Kỹ năng tra cứu văn bản quy phạm"],
        "MIS01": ["SQL, ERP (SAP, Oracle)", "Business Analysis", "Quản lý dự án IT", "Mô hình hoá quy trình (BPMN)"],
    }
    skills = skills_map.get(code, ["Kỹ năng chuyên ngành", "Tin học văn phòng", "Ngoại ngữ"])
    skill_list = "\n".join(f"- {s}" for s in skills)

    return f"""# Kỹ năng & Chương trình học ngành {info['name']} — HVNH (Mã: {code})

## Kỹ năng cần trang bị trong quá trình học
{skill_list}

## Định hướng học tập tại HVNH
- Năm 1-2: Nền tảng kinh tế, toán thống kê, tiếng Anh, luật cơ bản
- Năm 3: Các môn chuyên ngành {info['name']}, thực hành trên phần mềm
- Năm 4: Thực tập doanh nghiệp, khoá luận / chuyên đề tốt nghiệp

## Chứng chỉ nên có thêm
{"CPA, ACCA (kế toán quốc tế)" if code in ("ACT02","ACT04") else
 "CFA, FRM (tài chính, chứng khoán)" if code in ("FIN02","ECON01") else
 "AWS Certified, Google Cloud, CompTIA Security+" if code in ("IT01","FIN03") else
 "IELTS 7.0+, TOEIC 750+" if code in ("FL01","IB01","IB02") else
 "PMP (quản lý dự án) hoặc chứng chỉ chuyên ngành liên quan"}

## Lời khuyên từ thực tiễn
Sinh viên ngành {info['name']} nên tích cực tham gia các CLB học thuật, cuộc thi nghiên cứu khoa học, và thực tập sớm từ năm 3 để tăng khả năng cạnh tranh khi ra trường.
""".strip()


def build_doc_so_sanh(code: str, info: dict, all_majors: dict) -> str:
    """Document 4: So sánh + lời khuyên chọn ngành."""
    # Tìm các ngành cùng nhóm
    group_map = {
        ("ACT02", "ACT04"): ("Kế toán - Kiểm toán", "Chọn Kế toán nếu muốn làm trong doanh nghiệp; Kiểm toán nếu muốn vào Big4 hoặc kiểm soát nội bộ."),
        ("BANK02", "BANK03"): ("Ngân hàng truyền thống vs Số", "Ngân hàng phù hợp với ai thích tín dụng, giao dịch; Ngân hàng số phù hợp ai yêu công nghệ & sản phẩm số."),
        ("FIN02", "FIN03"): ("Tài chính vs Công nghệ tài chính", "Tài chính thiên về phân tích; Công nghệ tài chính thiên về lập trình và Fintech."),
        ("IT01", "DS01", "MIS01"): ("Nhóm CNTT & Dữ liệu", "IT01: lập trình rộng; DS01: data science; MIS01: hệ thống ERP/CRM cho doanh nghiệp."),
        ("IB01", "IB02"): ("Kinh doanh quốc tế vs Logistics", "IB01 thiên về thương mại, xuất nhập khẩu; IB02 thiên về vận chuyển và chuỗi cung ứng."),
    }
    group_name = "Nhóm ngành liên quan"
    group_advice = f"Ngành {info['name']} là lựa chọn phù hợp cho sinh viên yêu thích {'công nghệ và số hóa' if code in ('IT01','DS01','MIS01','BANK03','FIN03') else 'tài chính và đầu tư' if code in ('FIN02','ECON01','ACT02','ACT04') else 'kinh doanh và quản lý' if code in ('BUS02','BUS03','BUS07') else 'ngân hàng và tín dụng' if code in ('BANK02',) else 'pháp lý và tuân thủ' if code in ('LAW01',) else 'thương mại quốc tế' if code in ('IB01','IB02','FL01') else 'lĩnh vực chuyên sâu'}."
    for group_codes, (gname, gadv) in group_map.items():
        if code in group_codes:
            group_name = gname
            group_advice = gadv
            break

    related = [c for c in all_majors if c != code and any(j in all_majors[c]['related_jobs'] for j in info['related_jobs'])][:3]
    related_text = ", ".join(f"{c} ({all_majors[c]['name']})" for c in related) if related else "Xem thêm các ngành khác tại HVNH"

    return f"""# So sánh và lời khuyên chọn ngành {info['name']} — HVNH (Mã: {code})

## Nhóm: {group_name}
{group_advice}

## Ngành tương tự / liên quan
{related_text}

## Đặc điểm phù hợp với ngành {info['name']}
Bạn phù hợp với ngành này nếu:
- Có hứng thú với {'số liệu, phân tích và công nghệ' if code in ('IT01','DS01','MIS01','BANK03','FIN03','ACT02','ACT04') else 'giao tiếp, kinh doanh và quản lý' if code in ('BANK02','BUS02','BUS03','BUS07','IB01','FL01') else 'pháp lý, tuân thủ và hệ thống' if code in ('LAW01',) else 'tài chính, đầu tư và thị trường vốn' if code in ('FIN02','ECON01') else 'logistics và thương mại quốc tế'}
- Tổ hợp thi mạnh: {', '.join(info['subject_groups'][:2])}
- Điểm chuẩn 2024: {info.get('admission_score_2024') or 'Chưa có thông tin'}

## Hỏi đáp thường gặp
- **Ra trường làm gì?** → {info['career_paths'][0]}
- **Cần bằng gì thêm?** → Tùy vị trí, có thể cần CPA/CFA/chứng chỉ IT
- **Lương bao nhiêu?** → Phụ thuộc vào đơn vị và kinh nghiệm, nhìn chung cạnh tranh trong ngành tài chính-ngân hàng HVNH
- **Học tại HVNH có uy tín không?** → HVNH là trường đại học trực thuộc Ngân hàng Nhà nước Việt Nam, có uy tín cao trong lĩnh vực tài chính-ngân hàng
""".strip()


# ──────────────────────────────────────────────────────
# MAIN SEED FUNCTION
# ──────────────────────────────────────────────────────
def seed_majors():
    print(f"\n{'='*60}")
    print(f"  SEED: {len(HVNH_MAJORS)} ngành × 4 doc types + overview")
    print(f"  Target: 50-70 chunks trong ChromaDB '{COLLECTION_MAJORS}'")
    print(f"{'='*60}\n")

    client = get_chroma_client()
    col = get_or_create_collection(client, COLLECTION_MAJORS)
    before = col.count()
    print(f"  ChromaDB hiện tại: {before} documents\n")

    total = 0

    for code, info in HVNH_MAJORS.items():
        major_chunks = 0
        base_meta = {
            "major_code": code,
            "major_name": info["name"],
            "admission_score_2024": str(info.get("admission_score_2024") or ""),
            "quota": str(info["quota"]),
        }

        # DOC 1: Tuyển sinh
        c = ingest_text_to_collection(
            COLLECTION_MAJORS,
            build_doc_tuyen_sinh(code, info),
            source=f"hvnh_{code}_tuyen_sinh",
            extra_metadata={**base_meta, "doc_type": "tuyen_sinh"},
            chunk_size=500, chunk_overlap=50,
        )
        major_chunks += c

        # DOC 2: Nghề nghiệp
        c = ingest_text_to_collection(
            COLLECTION_MAJORS,
            build_doc_nghe_nghiep(code, info),
            source=f"hvnh_{code}_nghe_nghiep",
            extra_metadata={**base_meta, "doc_type": "nghe_nghiep"},
            chunk_size=500, chunk_overlap=50,
        )
        major_chunks += c

        # DOC 3: Kỹ năng
        c = ingest_text_to_collection(
            COLLECTION_MAJORS,
            build_doc_ky_nang(code, info),
            source=f"hvnh_{code}_ky_nang",
            extra_metadata={**base_meta, "doc_type": "ky_nang"},
            chunk_size=500, chunk_overlap=50,
        )
        major_chunks += c

        # DOC 4: So sánh
        c = ingest_text_to_collection(
            COLLECTION_MAJORS,
            build_doc_so_sanh(code, info, HVNH_MAJORS),
            source=f"hvnh_{code}_so_sanh",
            extra_metadata={**base_meta, "doc_type": "so_sanh"},
            chunk_size=500, chunk_overlap=50,
        )
        major_chunks += c

        total += major_chunks
        print(f"  [{code}] {info['name']:<45} → {major_chunks} chunks")

    # BONUS: Overview summary cho toàn bộ ngành (so sánh bảng)
    overview_lines = ["# Tổng quan 17 ngành hệ chuẩn Học viện Ngân hàng 2024-2025\n"]
    overview_lines.append("| Mã | Ngành | Chỉ tiêu | Điểm 2024 | Việc làm tiêu biểu |")
    overview_lines.append("|-----|-------|----------|-----------|---------------------|")
    for code, info in HVNH_MAJORS.items():
        overview_lines.append(
            f"| {code} | {info['name']} | {info['quota']} | "
            f"{info.get('admission_score_2024') or 'N/A'} | "
            f"{info['career_paths'][0][:50]} |"
        )
    overview_text = "\n".join(overview_lines)
    c = ingest_text_to_collection(
        COLLECTION_MAJORS,
        overview_text,
        source="hvnh_all_majors_overview_2024",
        extra_metadata={"doc_type": "majors_overview"},
        chunk_size=700, chunk_overlap=80,
    )
    total += c
    print(f"\n  [Overview] Bảng tổng hợp 17 ngành → {c} chunks")

    after = col.count()
    print(f"\n{'='*60}")
    print(f"  ✅ SEED HOÀN TẤT!")
    print(f"  Chunks mới thêm: {total}")
    print(f"  ChromaDB: {before} → {after} documents")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()
    seed_majors()
