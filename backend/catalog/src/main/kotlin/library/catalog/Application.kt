package library.catalog

import library.catalog.catalog.tables.references.BOOK_V1
import org.jooq.DSLContext
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController

@SpringBootApplication(proxyBeanMethods = false)
class Application

fun main(args: Array<String>) {
    runApplication<Application>(*args)
}

@RestController
class Books(private val db: DSLContext) {
    @GetMapping("/books")
    fun list() = db.selectFrom(BOOK_V1).orderBy(BOOK_V1.ID).fetchMaps()
}
