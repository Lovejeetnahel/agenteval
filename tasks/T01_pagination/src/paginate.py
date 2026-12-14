def paginate(items, page, per_page):
    total = len(items)
    pages = total // per_page
    start = (page - 1) * per_page - 1 if page > 1 else 0
    end = start + per_page
    return {"items": items[start:end], "page": page, "per_page": per_page,
            "total": total, "pages": pages}
