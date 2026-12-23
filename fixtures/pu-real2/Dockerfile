FROM node:22-alpine
WORKDIR /app
COPY . .
CMD ["node", "--test", "--test-reporter=tap", "test/worker.test.js"]
