var got = Ns.Slug.Make(" Hello World ");
System.Console.WriteLine($"DIFF::slug={got}");
return got == "hello-world" ? 0 : 1;
