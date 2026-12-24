module.exports = async ({github, context, core}) => {
  const {SHA} = process.env
  core.setOutput('sha', SHA)
  return typeof github.rest.repos.get
}
