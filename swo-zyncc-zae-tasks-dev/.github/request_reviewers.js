 module.exports = async ({github, context}) => {
  const fs = require('fs')
  const jsonString = fs.readFileSync('./.github/CONTENTOWNERS.json')
  const contentowners = JSON.parse(jsonString)

  const prNumber = context.payload.number
  const prAuthor = context.payload.pull_request.user?.login ?? context.payload.pull_request.login
  console.log(`Processing PR ${prNumber} by ${prAuthor}.`)

  const {data: pullRequest} = await github.rest.pulls.get({
    owner: context.repo.owner,
    repo: context.repo.repo,
    pull_number: prNumber,
  })

  if (pullRequest.draft) {
    console.log('Pull request is still a Draft, will only invite reviewers when ready for review.')
    return
  }

  const {data: changedFiles} = await github.rest.pulls.listFiles({
    owner: context.repo.owner,
    repo: context.repo.repo,
    pull_number: prNumber,
    per_page: 100,
  })

  const reviewers = new Set()
  for (const changedFile of changedFiles) {
    for (const [path, users] of Object.entries(contentowners)) {
      if (changedFile.filename.startsWith(path)) {
        let mappedUsers = users.filter(user => user != prAuthor)

        if (mappedUsers.length) {
          console.log(`Match found for ${path}, mapped users: ${mappedUsers.join(', ')}.`)
          mappedUsers.forEach(user => reviewers.add(user))
        }
      }
    }
  }

  if (!reviewers.size) {
    console.log('No reviewers to add.')
    return
  }

  const uniqueReviewers = [...reviewers]
  console.log(`Reviewers to add: ${uniqueReviewers.join(', ')}.`)
  await github.rest.pulls.requestReviewers({
    owner: context.repo.owner,
    repo: context.repo.repo,
    pull_number: prNumber,
    reviewers: uniqueReviewers,
  })
}
