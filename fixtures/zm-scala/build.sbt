ThisBuild / scalaVersion := "3.3.4"

lazy val root = (project in file("."))
  .settings(
    name := "calc",
    libraryDependencies += "org.scalameta" %% "munit" % "1.0.3" % Test
  )

// planted type error lives in its own project, so `bad/compile` fails alone
lazy val bad = (project in file("bad"))
