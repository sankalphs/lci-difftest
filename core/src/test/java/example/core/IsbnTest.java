package example.core;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvFileSource;

class IsbnTest {
  @Tag("fast")
  @ParameterizedTest
  @CsvFileSource(resources = "/isbn.csv")
  void checksum(String isbn, boolean ok) {
    assertThat(Isbn.valid(isbn)).isEqualTo(ok);
  }

  @Test
  void mapsYear() {
    assertThat(BookMapper.INSTANCE.view(new Book("1", "t", 1999)))
        .isEqualTo(new BookView("1", "t", "1999"));
  }
}
