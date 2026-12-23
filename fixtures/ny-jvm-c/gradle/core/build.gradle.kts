plugins {
    id("ny.conventions")
    alias(libs.plugins.kotlin)
}
kotlin { compilerOptions { allWarningsAsErrors = true } }
val genInfo = tasks.register("genInfo") {
    val v = project.version.toString()
    val out = layout.buildDirectory.dir("gen")
    inputs.property("v", v)
    outputs.dir(out)
    doLast { out.get().file("Info.kt").asFile.apply { parentFile.mkdirs() }.writeText("package ny.core\n\nconst val VERSION = \"$v\"\n") }
}
kotlin.sourceSets.main { kotlin.srcDir(genInfo) }
