package shapes

@main def cli(args: String*): Unit =
  println(s"shapes ${BuildInfo.version} (${BuildInfo.mode})")
  args.map(parse).foreach {
    case Right(s) => println(s.show)
    case Left(e) => System.err.println(e); sys.exit(2)
  }
