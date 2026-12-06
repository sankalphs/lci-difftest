plugins {
    kotlin("jvm") version "2.0.21"
}

allprojects {
    repositories { mavenCentral() }
}

dependencies {
    testImplementation(kotlin("test"))
}

tasks.test {
    useJUnitPlatform()
}
