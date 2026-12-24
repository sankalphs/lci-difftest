import { Injectable } from '@nestjs/common';

@Injectable()
export class AppService {
  getHello(): string {
    return `Hello ${process.env.WHO ?? 'World'}!`
  }

  async save(): Promise<void> {}

  saveAll(): void {
    this.save();
  }
}
