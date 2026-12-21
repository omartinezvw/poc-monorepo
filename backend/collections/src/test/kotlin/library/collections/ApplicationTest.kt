package library.collections

import org.junit.jupiter.api.Assertions.assertEquals
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.http.MediaType
import org.springframework.jdbc.core.JdbcTemplate
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get
import org.springframework.test.web.servlet.post
import org.springframework.transaction.annotation.Transactional

@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class ApplicationTest @Autowired constructor(private val http: MockMvc, private val db: JdbcTemplate) {
    @Test
    fun readsWithRuntimeRole() {
        assertEquals("collections_runtime", db.queryForObject("SELECT current_user", String::class.java))
        http.get("/actuator/health").andExpect { jsonPath("$.status") { value("UP") } }
        http.get("/collections").andExpect {
            status { isOk() }
            jsonPath("$") { isArray() }
        }
    }

    @Test
    fun rejectsUnknownBook() {
        http.post("/collections") {
            contentType = MediaType.APPLICATION_JSON
            content = """{"id":-503,"name":"Silver Shelf","bookId":-504}"""
        }.andExpect { status { isConflict() } }
        assertEquals(0, db.queryForObject("SELECT count(*) FROM collections.collection WHERE id = -503", Int::class.java)!!)
    }
}
