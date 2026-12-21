pluginManagement {
    repositories {
        mavenCentral()
        gradlePluginPortal()
    }
    plugins {
        kotlin("jvm") version "2.1.21"
        id("org.springframework.boot") version "3.5.7"
    }
}

rootProject.name = "open-modular-platform"
include("backend:catalog", "backend:collections", "backend:insights", "backend:book-finder")
