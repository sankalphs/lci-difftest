package example.app;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.test.context.ActiveProfiles;

@ActiveProfiles("it")
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class LibraryIT {
  @Autowired TestRestTemplate rest;

  @Test
  void home() {
    assertThat(rest.getForObject("/", String.class)).contains("Test library 1.4.0");
  }

  @Test
  void storesBooks() {
    var book = new example.core.Book("9780306406157", "Physics", 1980);
    assertThat(rest.postForEntity("/books", book, Void.class).getStatusCode().value())
        .isEqualTo(202);
    assertThat(rest.getForObject("/books", String.class)).contains("\"published\":\"1980\"");
  }
}
