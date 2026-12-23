import java.io.File

plugins {
    alias(libs.plugins.kotlin) apply false
}

allprojects {
    group = "fx"
    version = providers.gradleProperty("ver").getOrElse("1.2.0")
}

subprojects {
    tasks.withType<Test>().configureEach {
        useJUnitPlatform()
        ignoreFailures = providers.gradleProperty("soft").isPresent
        maxParallelForks = 1
        testLogging { events("failed", "skipped") }
        systemProperty("junit.jupiter.testmethod.order.default", "org.junit.jupiter.api.MethodOrderer\$MethodName")
    }
}

// planted: writes GITHUB_OUTPUT only when it runs; an up-to-date or cached task writes nothing
abstract class Stamp : DefaultTask() {
    @get:Input abstract val text: Property<String>
    @get:OutputFile abstract val out: RegularFileProperty

    @TaskAction
    fun run() {
        out.get().asFile.writeText(text.get() + "\n")
        System.getenv("GITHUB_OUTPUT")?.let { File(it).appendText("version=${text.get()}\n") }
        System.getenv("GITHUB_STEP_SUMMARY")?.let { File(it).appendText("version **${text.get()}**\n") }
    }
}

tasks.register<Stamp>("stamp") {
    text = project.version.toString()
    out = layout.buildDirectory.file("version.txt")
}

tasks.register<Exec>("tool") {
    commandLine("sh", "-c", "exit 42")
}

tasks.register("boom") {
    doLast { throw GradleException("planted") }
}

tasks.register("probe") {
    val ws = layout.projectDirectory.asFile.path
    doLast {
        println("DIFF::g.console=" + (System.console() == null))
        println("DIFF::g.ci=" + System.getenv("CI"))
        println("DIFF::g.tz=" + java.util.TimeZone.getDefault().rawOffset)
        println("DIFF::g.ws=" + (System.getenv("GITHUB_WORKSPACE") == ws))
        println("DIFF::g.stepvar=" + System.getenv("STEP_VAR"))
    }
}
