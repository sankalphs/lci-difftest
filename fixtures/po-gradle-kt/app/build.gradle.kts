plugins {
    application
}

java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

application {
    mainClass = "fx.App"
    applicationName = "inventory"
}

dependencies {
    implementation(project(":lib"))
    testImplementation(libs.junit)
    testRuntimeOnly(libs.launcher)
}

distributions {
    main {
        contents {
            // planted: the default data file is left out of the distribution
            exclude("**/items.csv")
        }
    }
}

tasks.named<ProcessResources>("processResources") {
    exclude("items.csv")
}
