void main (string[] args) {
    Test.init (ref args);
    Test.add_func ("/shelf/add", () => {
        var s = new Shelf ();
        int seen = 0;
        s.added.connect ((t) => { seen++; });
        try { s.add ("Emma"); s.add ("Kim"); } catch (ShelfError e) { Test.fail (); }
        assert_cmpint (seen, CompareOperator.EQ, 2);
    });
    Test.add_func ("/shelf/full", () => {
        var s = new Shelf ();
        for (int i = 0; i < 4; i++) try { s.add (@"b$i"); } catch (ShelfError e) { Test.fail (); }
        try { s.add ("x"); Test.fail (); } catch (ShelfError e) { assert (e is ShelfError.FULL); }
    });
    Test.add_func ("/shelf/longest", () => {
        var s = new Shelf ();
        try { s.add ("één"); s.add ("vier"); s.add ("zes"); } catch (ShelfError e) { Test.fail (); }
        assert_cmpstr (s.longest (), CompareOperator.EQ, "vier");
    });
    Test.run ();
}
