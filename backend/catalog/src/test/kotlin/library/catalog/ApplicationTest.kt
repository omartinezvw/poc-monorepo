package library.catalog

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.jdbc.core.JdbcTemplate
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get
import org.springframework.transaction.annotation.Transactional

@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class ApplicationTest @Autowired constructor(private val http: MockMvc, private val db: JdbcTemplate) {
    @Test
    fun readsWithRuntimeRole() {
        assertEquals("catalog_runtime", db.queryForObject("SELECT current_user", String::class.java))
        http.get("/actuator/health").andExpect { jsonPath("$.status") { value("UP") } }
        http.get("/books").andExpect {
            status { isOk() }
            jsonPath("$") { isArray() }
        }
    }

    @Test
    fun listsBooksWithoutMetadata() {
        db.update("INSERT INTO ingestion.author VALUES (-501, 'Iris Reed')")
        db.update("INSERT INTO ingestion.book VALUES (-502, 'Silver Pages', -501)")
        http.get("/books").andExpect {
            jsonPath("$[?(@.id == -502)].author_name") { value("Iris Reed") }
        }
    }
}
