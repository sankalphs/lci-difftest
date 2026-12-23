import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.kotlin)
    `java-library`
}

kotlin {
    jvmToolchain((findProperty("jdk") ?: "21").toString().toInt())
    compilerOptions {
        jvmTarget = JvmTarget.JVM_17
        allWarningsAsErrors = providers.gradleProperty("werror").isPresent
    }
}

java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

dependencies {
    testImplementation(libs.junit)
    testRuntimeOnly(libs.launcher)
}

dependencyLocking { lockAllConfigurations() }
