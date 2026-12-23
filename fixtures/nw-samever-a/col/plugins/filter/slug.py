def slug(s):
    return s.strip().lower().replace(" ", "-")


class FilterModule:
    def filters(self):
        return {"slug": slug}
