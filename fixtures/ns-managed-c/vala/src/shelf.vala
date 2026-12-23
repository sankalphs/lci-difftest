public errordomain ShelfError { FULL }

public class Shelf : Object {
    private GenericArray<string> books = new GenericArray<string> ();
    public signal void added (string title);
    public int length { get { return (int) books.length; } }

    public void add (string title) throws ShelfError {
        if (books.length >= Lim.MAX)
            throw new ShelfError.FULL ("no room for %s", title);
        books.add (title);
        added (title);
    }

    public string longest () {
        string best = "";
        books.foreach ((b) => { if (b.char_count () > best.char_count ()) best = b; });
        return best;
    }
}
