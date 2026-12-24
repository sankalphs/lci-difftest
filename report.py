from matplotlib import font_manager
print(font_manager.findfont("LuShop", fallback_to_default=False).rsplit("/", 1)[1])
