package library.collections

import jakarta.persistence.Entity
import jakarta.persistence.Id
import jakarta.persistence.Table
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.data.jpa.repository.Modifying
import org.springframework.data.jpa.repository.Query
import org.springframework.data.repository.Repository
import org.springframework.http.HttpStatus
import org.springframework.transaction.annotation.Transactional
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.ResponseStatus
import org.springframework.web.bind.annotation.RestController
import org.springframework.web.server.ResponseStatusException

@SpringBootApplication(proxyBeanMethods = false)
class Application

fun main(args: Array<String>) {
    runApplication<Application>(*args)
}

@Entity
@Table(schema = "collections", name = "collection")
class BookCollection(@Id val id: Long, val name: String, val bookId: Long) {
    protected constructor() : this(0, "", 0)
}

interface Collections : Repository<BookCollection, Long> {
    @Query(nativeQuery = true, value = """
        SELECT c.id, c.name, c.book_id AS "bookId", b.title
        FROM collections.collection c JOIN catalog.book_v1 b ON b.id = c.book_id
        ORDER BY c.id
    """)
    fun list(): List<Map<String, Any>>

    @Transactional
    @Modifying
    @Query(nativeQuery = true, value = """
        INSERT INTO collections.collection (id, name, book_id)
        SELECT :id, :name, b.id FROM catalog.book_v1 b WHERE b.id = :bookId
        ON CONFLICT (id) DO NOTHING
    """)
    fun insert(id: Long, name: String, bookId: Long): Int
}

@RestController
class CollectionController(private val collections: Collections) {
    @GetMapping("/collections")
    fun list() = collections.list()

    @PostMapping("/collections")
    @ResponseStatus(HttpStatus.CREATED)
    fun create(@RequestBody item: BookCollection): BookCollection {
        if (item.name.isBlank()) throw ResponseStatusException(HttpStatus.BAD_REQUEST)
        if (collections.insert(item.id, item.name, item.bookId) == 0)
            throw ResponseStatusException(HttpStatus.CONFLICT, "Duplicate collection or unknown book")
        return item
    }
}
