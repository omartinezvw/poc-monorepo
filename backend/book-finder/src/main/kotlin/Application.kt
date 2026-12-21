package library.finder

import org.jooq.DSLContext
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.bind.annotation.RestController

@SpringBootApplication(proxyBeanMethods = false)
class Application

fun main(args: Array<String>) {
    runApplication<Application>(*args)
}

data class BookReference(val id: String, val title: String)

@RestController
class Search(private val db: DSLContext) {
    @GetMapping("/books/search")
    fun search(@RequestParam q: String): List<BookReference> {
        if (q.isBlank()) return emptyList()
        return db.fetch("""
            SELECT id::text, title FROM catalog.book_v1
            WHERE strpos(lower(title), lower(?)) > 0
            ORDER BY lower(title), id LIMIT 25
        """, q.trim()).map { BookReference(it[0].toString(), it[1].toString()) }
    }
}
