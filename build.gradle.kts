plugins {
    base
    kotlin("jvm") apply false
    id("org.springframework.boot") apply false
}

project(":backend").subprojects {
    apply(plugin = "org.jetbrains.kotlin.jvm")
    apply(plugin = "org.springframework.boot")
    repositories { mavenCentral() }
    dependencies {
        add("implementation", platform(org.springframework.boot.gradle.plugin.SpringBootPlugin.BOM_COORDINATES))
        add("implementation", "org.springframework.boot:spring-boot-starter-web")
        add("implementation", "org.springframework.boot:spring-boot-starter-actuator")
        add("implementation", "com.fasterxml.jackson.module:jackson-module-kotlin")
        add("implementation", kotlin("reflect"))
        add("runtimeOnly", "org.postgresql:postgresql")
        add("testImplementation", "org.springframework.boot:spring-boot-starter-test")
        add("testRuntimeOnly", "org.junit.platform:junit-platform-launcher")
    }
    tasks.withType<Test>().configureEach {
        useJUnitPlatform()
        outputs.upToDateWhen { false }
    }
}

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
