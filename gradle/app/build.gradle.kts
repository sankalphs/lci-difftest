plugins {
    id("ny.conventions")
    alias(libs.plugins.kotlin)
    application
}
dependencies { implementation(project(":core")) }
application { mainClass = "ny.app.MainKt" }
tasks.register("printVersion") {
    val v = project.version.toString()
    doLast { println(v) }
}
