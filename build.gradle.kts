plugins { base }

repositories { mavenCentral() }

val jooq by configurations.creating
dependencies {
    jooq("org.jooq:jooq-codegen:3.19.24")
    jooq("org.postgresql:postgresql:42.7.7")
    jooq("org.glassfish.jaxb:jaxb-runtime:4.0.5")
}

tasks.register<JavaExec>("generateCatalog") {
    classpath = jooq
    mainClass.set("org.jooq.codegen.GenerationTool")
    args(System.getenv("JOOQ_CONFIG") ?: "contracts/database/jooq.xml")
}
