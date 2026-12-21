dependencies {
    implementation("org.springframework.boot:spring-boot-starter-jooq")
}

kotlin.sourceSets.main { kotlin.srcDir(rootProject.file("contracts/database/v1/kotlin")) }
tasks.compileKotlin { dependsOn(":generateCatalog") }
