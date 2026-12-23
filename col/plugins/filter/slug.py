def slug(s):
    return s.lower().replace(" ", "-")


class FilterModule:
    def filters(self):
        return {"slug": slug}
