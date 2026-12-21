package library.insights

import jakarta.persistence.Entity
import jakarta.persistence.Id
import jakarta.persistence.Table
import java.time.Instant
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.data.jpa.repository.Query
import org.springframework.data.repository.Repository
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController

@SpringBootApplication(proxyBeanMethods = false)
class Application

fun main(args: Array<String>) {
    runApplication<Application>(*args)
}

@Entity
@Table(schema = "insights")
class Snapshot(@Id var id: Long = 0, var collectionId: Long = 0, var createdAt: Instant = Instant.EPOCH)

interface Snapshots : Repository<Snapshot, Long> {
    @Query(nativeQuery = true, value = """
        SELECT c.id AS "collectionId", c.name, count(s.id) AS "snapshotCount",
               max(s.created_at) AS "lastSnapshotAt"
        FROM collections.collection_v1 c
        LEFT JOIN insights.snapshot s ON s.collection_id = c.id
        GROUP BY c.id, c.name ORDER BY c.id
    """)
    fun statistics(): List<Map<String, Any?>>
}

@RestController
class Statistics(private val snapshots: Snapshots) {
    @GetMapping("/statistics")
    fun list() = snapshots.statistics()
}
