package example.app;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest
class BookControllerTest {
  @Autowired MockMvc mvc;

  @Test
  void home() throws Exception {
    mvc.perform(get("/")).andExpect(content().json("{\"library\":\"Town library 1.4.0\"}"));
  }

  @Test
  void refusesBadIsbn() throws Exception {
    mvc.perform(
            post("/books")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"isbn\":\"1\",\"title\":\"x\",\"year\":1}"))
        .andExpect(status().isUnprocessableEntity());
  }
}
