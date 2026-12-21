package library.finder

import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get

@SpringBootTest
@AutoConfigureMockMvc
class SearchTest @Autowired constructor(private val http: MockMvc) {
    @Test
    fun searchAsRuntime() {
        http.get("/actuator/health").andExpect { status { isOk() } }
        for (term in listOf(" ", "' OR true --")) {
            http.get("/books/search") { param("q", term) }.andExpect {
                status { isOk() }
                jsonPath("$") { isEmpty() }
            }
        }
    }
}
