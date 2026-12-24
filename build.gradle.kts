import org.gradle.process.ExecOperations

// The signing block of an Android project without the Android plugin.


val jar by tasks.registering(Jar::class) { from("app"); archiveFileName = "notes.jar"; destinationDirectory = layout.buildDirectory }

abstract class Sign @Inject constructor(private val ops: ExecOperations) : DefaultTask() {
    @get:Input abstract val password: Property<String>
    @get:Input abstract val files: ListProperty<String>
    @TaskAction fun run() { ops.exec { commandLine(listOf("jarsigner", "-storepass", password.get()) + files.get()) } }
}

tasks.register<Sign>("signRelease") {
    dependsOn(jar)
    password = providers.gradleProperty("RELEASE_PASSWORD")
    files = listOf("-keystore", "release.jks", "build/notes.jar", "release")
}
