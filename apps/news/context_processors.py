def news(request):
    from .models import NewsSettings

    return {"news_in_menu": NewsSettings.load().show_in_menu}
