const string DOMAIN = "bin";
unowned string tr (string s) { return dgettext (DOMAIN, s); }

int main (string[] args) {
    Intl.setlocale (LocaleCategory.ALL, "");
    Intl.bindtextdomain (DOMAIN, Environment.get_variable ("LOCALEDIR"));
    Intl.bind_textdomain_codeset (DOMAIN, "UTF-8");
    try {
        var b = resources_lookup_data ("/ns/shelf/banner.txt", ResourceLookupFlags.NONE);
        stdout.write (b.get_data ());
    } catch (Error e) { return 4; }
    int n = args.length > 1 ? int.parse ((!) args[1]) : 1;
    print ("%s\n", tr ("Books on the shelf"));
    print (dngettext (DOMAIN, "%d book\n", "%d books\n", n), n);
    return 0;
}
