ERLC ?= erlc
all:
	mkdir -p ebin
	$(ERLC) $(ERLFLAGS) -o ebin src/*.erl
test: all
	$(ERLC) -o ebin test/*.erl
	mkdir -p reports
	erl -noshell -pa ebin -eval 'R=eunit:test(rq,[verbose,{report,{eunit_surefire,[{dir,"reports"}]}}]),halt(case R of ok->0;_->1 end).'
