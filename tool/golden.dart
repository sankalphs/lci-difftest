import 'dart:io';
import '../lib/ics.dart';

final cases = {
  'winter': Event(DateTime.utc(2026, 1, 5, 23, 45), 30),
  'summer': Event(DateTime.utc(2026, 7, 5, 12), 45),
};

void main() {
  final update = (Platform.environment['UPDATE_GOLDEN'] ?? '').isNotEmpty;
  var bad = 0;
  final files = Directory('golden').listSync().map((f) => f.path).toList();
  print('order independent: ${files.length}');
  cases.forEach((name, e) {
    final f = File('golden/$name.txt');
    if (update) {
      f.writeAsStringSync(e.render());
    } else if (f.readAsStringSync() != e.render()) {
      print('::error file=golden/$name.txt,line=2::golden $name differs');
      bad++;
    }
  });
  exit(bad == 0 ? 0 : 10 + bad);
}
