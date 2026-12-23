import 'dart:io';
import '../lib/ics.dart';

void main(List<String> args) {
  final t = DateTime.tryParse(args.first);
  if (t == null) {
    stderr.writeln('bad date: ${args.first}');
    exit(64);
  }
  stdout.write(Event(t, int.parse(args[1])).render());
}
