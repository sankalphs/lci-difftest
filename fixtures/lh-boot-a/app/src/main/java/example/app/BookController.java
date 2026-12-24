package example.app;

import example.core.Book;
import example.core.BookMapper;
import example.core.BookView;
import example.core.Isbn;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class BookController {
  private final List<Book> books = new CopyOnWriteArrayList<>();
  private final String name;
  private final String version;

  public BookController(
      @Value("${library.name}") String name, @Value("${library.version}") String version) {
    this.name = name;
    this.version = version;
  }

  @GetMapping("/")
  public Map<String, String> home() {
    return Map.of("library", name + " " + version);
  }

  @GetMapping("/books")
  public List<BookView> list() {
    return books.stream().map(BookMapper.INSTANCE::view).toList();
  }

  @PostMapping("/books")
  public ResponseEntity<Void> add(@RequestBody Book book) {
    if (!Isbn.valid(book.isbn())) {
      return ResponseEntity.unprocessableEntity().build();
    }
    books.add(book);
    return ResponseEntity.accepted().build();
  }
}
