<template>
  <article class="panel course-card" :class="{ compact }">
    <img :src="asset(course.cover)" :alt="course.name + '课程封面'" />
    <div class="course-card-content">
      <div class="course-title">
        <h2>{{ course.name }}</h2>
        <span class="badge" :class="{ muted: course.archived }">
          {{course.archived ? "已归档" : "进行中"}}
        </span>
        <span class="teacher">授课教师：{{ course.teacher }}</span>
        <button class="icon-button"
          :aria-label="course.archived ? '恢复课程' : '归档课程'" @click="$emit('archive', course)">
          <AppIcon :name="course.archived ? 'book' : 'download'" :size="18" />
        </button>
        <button v-if="deletable" class="icon-button" :aria-label="'删除课程' + course.name"
          @click="$emit('delete', course)">
          <AppIcon name="trash" :size="18" />
        </button>
      </div>
      <p class="course-chapter">{{ course.chapter }}</p>
      <span v-if="course._remote === false" class="badge amber">本机课程 · 尚未同步</span>
      <p class="course-description">{{ course.description }}</p>
      <div class="course-progress">
        <div class="progress-track">
          <i :style="{ width: course.progress + '%' }" />
        </div>
        <span>{{ course.progress }}%</span>
        <span>{{ Math.round((course.progress * course.lessons) / 100) }} /{{ course.lessons }} 节</span>
      </div>
      <div class="course-card-footer">
        <div>
          <AppIcon name="file" /><span><strong>{{ materialCount }} 份资料</strong><small>讲义 · 课堂笔记</small></span>
        </div>
        <div class="course-exercise">
          <AppIcon name="edit" /><span><strong>知识巩固</strong><small>练习与理解同步</small></span>
        </div>
        <router-link :to="'/app/courses/' + course.id" class="button primary">{{ course.archived ? "查看课程" : "继续学习"}}
          <AppIcon name="chevron" :size="18" />
        </router-link>
      </div>
    </div>
  </article>
</template>
<script lang="ts">
import { defineComponent } from "vue";
import { asset } from "../utils/assets";
export default defineComponent({
  name: "CourseCard",
  props: {
    course: { type: Object, required: true },
    materialCount: { type: Number, default: 0 },
    compact: Boolean,
    deletable: Boolean,
  },
  methods: { asset },
});
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
@media (min-width: 768px) {
  .course-card.compact {
    min-height: 96px;
  }
  .course-card.compact > img {
    width: 145px;
    @apply tw-min-h-0;
    height: 72px;
  }
  .course-card.compact .course-card-content {
    @apply tw-grid;
    grid-template-columns: minmax(0, 1fr) 155px;
    @apply tw-gap-x-[20px];
  }
  .course-card.compact .course-title {
    grid-column: 1 / -1;
  }
  .course-card.compact .course-title h2 {
    font-size: 20px;
  }
  .course-card.compact .course-chapter {
    margin: 5px 0;
    font-size: 13px;
  }
  .course-card.compact .course-description {
    @apply tw-hidden;
  }
  .course-card.compact .course-progress {
    grid-column: 1;
    @apply tw-gap-[10px];
    font-size: 10px;
  }
  .course-card.compact .course-progress .progress-track {
    height: 6px;
  }
  .course-card.compact .course-card-footer {
    grid-column: 2;
    grid-row: 2 / 4;
    border: 0;
    padding: 0;
    margin: 0;
  }
  .course-card.compact .course-card-footer > div {
    @apply tw-hidden;
  }
  .course-card.compact .course-card-footer > .button {
    padding: 6px 15px;
    min-height: 36px;
    font-size: 12px;
    @apply tw-w-full;
  }
}
.course-card {
  @apply tw-flex;
  @apply tw-gap-[24px];
  padding: 16px;
  margin-bottom: 13px;
}
.course-card > img {
  width: 184px;
  min-height: 190px;
  @apply tw-object-cover;
  border: 1px solid #143d5d;
  @apply tw-rounded-[6px];
}
.course-card .course-card-content {
  flex: 1;
  @apply tw-min-w-0;
}
.course-title {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[12px];
}
.course-title h2 {
  font-size: 23px;
  margin: 0;
}
.course-title .teacher {
  margin-left: auto;
  color: #8db6d6;
  font-size: 11px;
}
.course-title .icon-button {
  width: 25px;
  height: 30px;
}
.course-chapter {
  font-size: 17px;
  color: #a9d2f4;
  margin: 7px 0;
}
.course-description {
  font-size: 13px;
  color: #9cbfe0;
  max-width: 470px;
  margin-bottom: 13px;
  line-height: 1.8;
}
.course-progress {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[15px];
  font-size: 12px;
  color: #a3cbed;
}
.course-progress .progress-track {
  flex: 1;
}
.course-progress > span:last-child {
  @apply tw-whitespace-nowrap;
}
.course-card-footer {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[18px];
  border-top: 1px solid #15374c;
  margin-top: 15px;
  padding-top: 13px;
}
.course-card-footer > div {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[12px];
}
.course-card-footer > div .app-icon {
  color: #2a9aff;
}
.course-card-footer > div strong {
  @apply tw-font-medium tw-block;
  font-size: 13px;
}
.course-card-footer > div small {
  color: #83acca;
  font-size: 11px;
  @apply tw-block;
  margin-top: 3px;
}
.course-card-footer .course-exercise {
  padding-left: 20px;
  border-left: 1px solid #183b54;
}
.course-card-footer .course-exercise .app-icon {
  color: theme('colors.notice-amber');
}
.course-card-footer > .button {
  margin-left: auto;
  min-height: 43px;
  font-size: 14px;
  padding: 8px 19px;
}
@media (min-width: 1600px) {
  .course-card > img {
    width: 215px;
  }
}
@media (max-width: 1390px) and (min-width: 1200px) {
  .course-card {
    @apply tw-gap-[16px];
  }
  .course-card > img {
    width: 140px;
  }
  .course-card .course-title h2 {
    font-size: 21px;
  }
  .course-card .teacher {
    @apply tw-hidden;
  }
  .course-card .course-exercise {
    @apply tw-hidden;
  }
}
@media (max-width: 1199px) {
  .course-card {
    @apply tw-gap-[16px];
  }
  .course-card > img {
    width: 145px;
  }
  .course-card .course-title .teacher {
    @apply tw-hidden;
  }
  .course-card .course-exercise {
    @apply tw-hidden;
  }
}
@media (max-width: 767px) {
  .course-card {
    @apply tw-gap-[12px];
    padding: 13px;
    @apply tw-items-start;
  }
  .course-card > img {
    width: 75px;
    height: 95px;
    @apply tw-min-h-0;
  }
  .course-card .course-card-content {
    @apply tw-min-w-0;
  }
  .course-card .course-title {
    @apply tw-gap-[7px];
    @apply tw-flex-wrap;
  }
  .course-card .course-title h2 {
    font-size: 18px;
  }
  .course-card .course-title .badge {
    font-size: 9px;
    padding: 1px 5px;
  }
  .course-card .course-title .icon-button {
    margin-left: auto;
    width: 22px;
  }
  .course-card .course-chapter {
    font-size: 12px;
    margin: 6px 0;
  }
  .course-card .course-description {
    @apply tw-hidden;
  }
  .course-card .course-progress {
    @apply tw-flex-wrap;
    gap: 6px 12px;
    font-size: 10px;
  }
  .course-card .course-progress .progress-track {
    @apply tw-w-full;
    flex-basis: 100%;
    height: 5px;
  }
  .course-card .course-card-footer {
    @apply tw-gap-[8px];
    margin-top: 10px;
    padding-top: 10px;
  }
  .course-card .course-card-footer > div {
    @apply tw-hidden;
  }
  .course-card .course-card-footer > .button {
    font-size: 12px;
    padding: 5px 10px;
    min-height: 36px;
    @apply tw-w-full;
  }
}
@media (max-width: 380px) {
  .course-card .course-title h2 {
    font-size: 16px;
  }
}
</style>
