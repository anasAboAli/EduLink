def favorite_count(request):
    favorite_ids = request.session.get("favorite_courses", [])
    return {"favorite_count": len(favorite_ids)}
