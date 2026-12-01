package nb.proc;

import java.io.*;
import java.util.*;
import javax.annotation.processing.*;
import javax.lang.model.SourceVersion;
import javax.lang.model.element.*;

@SupportedAnnotationTypes("nb.proc.Named")
public class NamedProcessor extends AbstractProcessor {
    private final Map<String, String> names = new TreeMap<>();
    @Override public SourceVersion getSupportedSourceVersion() { return SourceVersion.latest(); }
    @Override public boolean process(Set<? extends TypeElement> a, RoundEnvironment env) {
        for (Element e : env.getElementsAnnotatedWith(Named.class)) names.put(e.getAnnotation(Named.class).value(), e.toString());
        if (env.processingOver() && !names.isEmpty())
            try (Writer w = processingEnv.getFiler().createSourceFile("nb.api.Registry").openWriter()) {
                w.write("package nb.api;\npublic final class Registry { public static final String[] NAMES = {");
                for (String n : names.keySet()) w.write('"' + n + "\",");
                w.write("}; }\n");
            } catch (IOException e) { throw new UncheckedIOException(e); }
        return true;
    }
}
